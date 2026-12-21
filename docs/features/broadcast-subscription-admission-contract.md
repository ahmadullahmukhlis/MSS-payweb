# Add broadcast subscription admission contract

API module: `pyweb.broadcast_batch_channel_admission`.

- `channel_inventory(channels,*,maximum=32)`: `channel_inventory(['orders.1'])==('orders.1',)`.
- `subscription_changes(current,requested,*,maximum=32)`: `subscription_changes(['a'],['b'])=={'join':('b',),'leave':('a',),'keep':()}`.
- `authorized_subscription_changes(policy,user,current,requested,*,maximum=32)`: `authorized_subscription_changes(policy,1,[],['orders.1'])['join']==('orders.1',)`.
- `subscription_report(policy,user,channels,*,maximum=32)`: `subscription_report(policy,1,['orders.2'])['denied']==('orders.2',)`.
- `authorized_channel_union(policy,user,current,additional,*,maximum=32)`: `authorized_channel_union(policy,1,['orders.1'],['orders.1'])==('orders.1',)`.
- `authorized_channel_filter(policy,user,channels,*,maximum=32)`: `authorized_channel_filter(policy,1,['orders.1','orders.2'])==('orders.1',)`.
- `revoke_denied_channels(policy,user,channels,*,maximum=32)`: `revoke_denied_channels(policy,1,['orders.2'])['leave']==('orders.2',)`.
- `require_subscription(policy,user,channel,current,*,maximum=32)`: `require_subscription(policy,1,'orders.1',['orders.1'])=='orders.1'`.
- `subscription_capacity(channels,*,maximum=32)`: `subscription_capacity(['a'],maximum=2)==1`.
- `subscribe_batch(policy,user,channels,subscribe,unsubscribe,*,maximum=32)`: `subscribe_batch(policy,1,['orders.1'],lambda c:None,lambda c:None)==('orders.1',)`.

CI execution required before release.
