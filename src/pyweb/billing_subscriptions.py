"""Provider-hosted Stripe subscription management for authorized customers."""
import re
from urllib.parse import urlsplit
import httpx


def _identifier(value, prefix):
    if not isinstance(value, str) or not re.fullmatch(prefix+r'_[A-Za-z0-9_]{1,240}', value):
        raise ValueError('Invalid provider identifier')
    return value


def _request_key(value):
    if not isinstance(value, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,255}', value):
        raise ValueError('Invalid idempotency key')
    return value


class StripeSubscriptions:
    """Caller must authorize customer ownership before invoking these methods."""
    def __init__(self, secret, prices, return_url, *, client=None):
        if not secret or not prices:
            raise ValueError('Configure Stripe secret and approved prices')
        url=urlsplit(return_url)
        if url.scheme!='https' or not url.hostname or url.username or url.password or url.fragment:
            raise ValueError('A trusted HTTPS return URL is required')
        self.secret=secret
        self.prices={name:_identifier(value,'price') for name,value in prices.items()}
        self.return_url=return_url
        self.client=client or httpx.Client(timeout=20,follow_redirects=False)

    def _call(self,method,path,data=None,request_id=None):
        headers={'Idempotency-Key':_request_key(request_id)} if request_id is not None else {}
        response=self.client.request(method,'https://api.stripe.com/v1'+path,
                                     auth=(self.secret,''),headers=headers,data=data)
        response.raise_for_status()
        result=response.json()
        if not isinstance(result,dict):
            raise ValueError('Invalid provider response')
        return result

    def portal(self, customer, request_id):
        customer=_identifier(customer,'cus')
        result=self._call('POST','/billing_portal/sessions',
                          {'customer':customer,'return_url':self.return_url},_request_key(request_id))
        url=urlsplit(result['url'])
        if url.scheme!='https' or url.hostname!='billing.stripe.com' or url.username or url.password or url.port not in (None,443):
            raise ValueError('Unexpected provider portal URL')
        return {'id':result['id'],'url':result['url']}

    def subscription(self, customer, subscription_id):
        customer=_identifier(customer,'cus')
        subscription_id=_identifier(subscription_id,'sub')
        result=self._call('GET','/subscriptions/'+subscription_id)
        if result.get('id')!=subscription_id or result.get('customer')!=customer:
            raise PermissionError('Subscription does not belong to customer')
        return result

    def set_cancel_at_period_end(self,customer,subscription_id,*,cancel,request_id):
        if type(cancel) is not bool:
            raise ValueError('Expected boolean cancellation flag')
        key=_request_key(request_id)
        self.subscription(customer,subscription_id)
        result=self._call('POST','/subscriptions/'+subscription_id,
                          {'cancel_at_period_end':'true' if cancel else 'false'},key)
        return self._summary(result,customer,subscription_id)

    def change_plan(self,customer,subscription_id,plan,*,proration,request_id):
        if plan not in self.prices or proration not in ('none','create_prorations','always_invoice'):
            raise ValueError('Invalid plan or proration policy')
        key=_request_key(request_id)
        current=self.subscription(customer,subscription_id)
        items=current.get('items',{})
        rows=items.get('data',[])
        if items.get('has_more') or len(rows)!=1:
            raise ValueError('Only single-item subscriptions are supported')
        item=_identifier(rows[0]['id'],'si')
        quantity=rows[0].get('quantity',1)
        if type(quantity) is not int or quantity<1:
            raise ValueError('Unsupported subscription quantity')
        result=self._call('POST','/subscriptions/'+subscription_id,
            {'items[0][id]':item,'items[0][price]':self.prices[plan],
             'items[0][quantity]':str(quantity),'proration_behavior':proration,
             'payment_behavior':'error_if_incomplete'},key)
        return self._summary(result,customer,subscription_id)

    @staticmethod
    def _summary(result,customer,subscription_id):
        if result.get('customer')!=customer or result.get('id')!=subscription_id:
            raise ValueError('Unexpected subscription response')
        return {'id':subscription_id,'status':result['status'],
                'cancel_at_period_end':result.get('cancel_at_period_end',False)}
