"""Explicit outbound GitHub issue-comment transport for Converse.

Configure a repository-scoped installation token supplier. The application
must verify the repository identity/name binding and provide a current
destination policy. GitHub comment creation has no guaranteed idempotency
key; do not blindly retry a failed or uncertain submission.
"""
import re
import httpx
from .orm_tools import sync_call
from .http_json_body_strict import decode_strict_json
from .http_response_stream_budget import bounded_chunks


class GitHubDeliveryError(RuntimeError):
    """Sanitized error; submission may have succeeded."""


def _id(value):
    return type(value) is int and 1<=value<2**63


def _component(value,maximum):
    if (not isinstance(value,str) or not 1<=len(value)<=maximum
            or not re.fullmatch(r"[A-Za-z0-9_.-]+",value) or value in (".","..")):
        raise ValueError("Invalid repository component")
    return value


def plain_comment(text):
    if not isinstance(text,str) or not text.strip():
        raise ValueError("Invalid comment")
    try:
        if len(text.encode("utf-8"))>4000:raise ValueError("Comment exceeds budget")
    except UnicodeError:raise ValueError("Invalid comment") from None
    if any(ord(c)<32 and c not in "\n\t" or ord(c)==127 for c in text):
        raise ValueError("Invalid comment characters")
    # Indented code blocks avoid interpreting generated Markdown, mentions,
    # issue references and HTML as active rich text.
    return "\n".join("    "+line for line in text.split("\n"))


class GitHubSender:
    def __init__(self,repository_id,owner,repository,token_for,authorize,*,client=None):
        if not _id(repository_id) or not callable(token_for) or not callable(authorize):
            raise ValueError("Explicit repository, credentials and policy required")
        self.repository_id=repository_id
        self.owner=_component(owner,39)
        self.repository=_component(repository,100)
        self.token_for,self.authorize=token_for,authorize
        self._owns=client is None
        self.client=client if client is not None else httpx.Client(timeout=10,follow_redirects=False)
        self._closed=False

    def __call__(self,repository_id,issue_number,text,comment_id):
        if self._closed:raise RuntimeError("Sender closed")
        if (not _id(repository_id) or repository_id!=self.repository_id
                or not _id(issue_number) or not _id(comment_id)):
            raise ValueError("Invalid comment destination")
        body=plain_comment(text)
        if sync_call(self.authorize,repository_id,issue_number,comment_id) is not True:
            raise PermissionError("Comment delivery denied")
        token=sync_call(self.token_for,repository_id)
        if not isinstance(token,str) or not re.fullmatch(r"[A-Za-z0-9_-]{16,512}",token):
            raise PermissionError("Installation credentials unavailable")
        url=f"https://api.github.com/repos/{self.owner}/{self.repository}/issues/{issue_number}/comments"
        headers={"Authorization":"Bearer "+token,"Accept":"application/vnd.github+json",
                 "Accept-Encoding":"identity","X-GitHub-Api-Version":"2022-11-28"}
        try:
            with self.client.stream("POST",url,json={"body":body},headers=headers,
                                    timeout=10,follow_redirects=False) as response:
                if response.status_code!=201:raise ValueError("Unexpected delivery status")
                codings=response.headers.get_list("content-encoding")
                if codings and [v.strip().lower() for v in codings]!=["identity"]:
                    raise ValueError("Unsupported encoding")
                lengths=response.headers.get_list("content-length")
                if len(lengths)>1 or lengths and (not lengths[0].isascii() or not lengths[0].isdecimal()
                        or len(lengths[0])>10 or int(lengths[0])>65536):
                    raise ValueError("Invalid response length")
                if lengths and "transfer-encoding" in response.headers:raise ValueError("Ambiguous response framing")
                chunks=(iter((response.content,)) if response.is_stream_consumed else response.iter_raw())
                raw=b"".join(bounded_chunks(chunks,max_bytes=65536,max_chunks=4096))
                if lengths and len(raw)!=int(lengths[0]):raise ValueError("Response length mismatch")
            result=decode_strict_json(raw,max_bytes=65536)
            if (not isinstance(result,dict) or not _id(result.get("id"))
                    or result.get("issue_url")!=url.removesuffix("/comments")):
                raise ValueError("Unconfirmed destination")
            return {"repository_id":repository_id,"issue_number":issue_number,"comment_id":result["id"]}
        except (httpx.HTTPError,ValueError,TypeError,UnicodeError,RecursionError):
            raise GitHubDeliveryError("GitHub comment delivery could not be confirmed") from None

    def close(self):
        if not self._closed:
            self._closed=True
            if self._owns:self.client.close()
    def __enter__(self):return self
    def __exit__(self,*exc):self.close()
