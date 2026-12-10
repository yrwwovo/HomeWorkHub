"""可信代理与真实客户端 IP。

只在 TCP 对端命中 TRUSTED_PROXIES 时才采信 X-Forwarded-For，
且从右向左跳过可信代理，取第一个不可信地址，避免客户端伪造最左段。
"""
import ipaddress

from flask import current_app, has_request_context, request


def _is_trusted(addr: str) -> bool:
    try:
        ip = ipaddress.ip_address(addr)
    except ValueError:
        return False
    for item in current_app.config.get("TRUSTED_PROXIES", ()):
        try:
            if ip in ipaddress.ip_network(item, strict=False):
                return True
        except ValueError:
            continue
    return False


def get_client_ip() -> str | None:
    """返回用于审计/限流的客户端 IP；没有请求上下文时返回 None。"""
    if not has_request_context():
        return None
    remote = request.remote_addr
    if not remote:
        return None
    if not _is_trusted(remote):
        # 直连请求一律以 TCP 对端为准，忽略客户端自带的 XFF。
        return remote
    forwarded = request.headers.get("X-Forwarded-For", "")
    hops = [h.strip() for h in forwarded.split(",") if h.strip()]
    for hop in reversed(hops):
        if _is_trusted(hop):
            continue
        try:
            ipaddress.ip_address(hop)
        except ValueError:
            continue
        return hop
    return remote
