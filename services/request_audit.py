"""Request metadata for audit records, never for authorization or identity proof."""
import os
from ipaddress import ip_address
from flask import has_request_context, request


def client_ip_details():
    if not has_request_context():
        return None, None
    # Only consume forwarding headers in our Render deployment. The source is
    # retained so an edge-reported address is distinguishable from a socket peer.
    if os.environ.get('RENDER') == 'true':
        for header in ('CF-Connecting-IP', 'True-Client-IP', 'X-Forwarded-For'):
            value = request.headers.get(header, '').split(',')[0].strip()
            try:
                return str(ip_address(value)), header
            except ValueError:
                continue
    try:
        return str(ip_address(request.remote_addr)), 'connection'
    except (ValueError, TypeError):
        return None, None


def request_ip():
    return client_ip_details()[0]


def request_ip_source():
    return client_ip_details()[1]


def request_browser():
    return request.headers.get('User-Agent', '')[:1024] or None if has_request_context() else None


def request_path():
    return request.path[:255] if has_request_context() else None
