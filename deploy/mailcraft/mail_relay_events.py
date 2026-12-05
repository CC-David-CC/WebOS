"""Receive SMTP2GO delivery outcomes for approved WebOS messages."""
import asyncio
from hashlib import sha256
import hmac
import re

from aiohttp import web

from mail_billing import BillingError, RELAY_HEADER, parse_json, wire


PATH = '/api/mailcraft/relay-events'
MAX_NOTIFICATION = 65536


def attach_relay_events(app, billing, settings):
    token = settings['token']
    username = settings['smtpUsername']
    if (not isinstance(token,str) or not re.fullmatch(r'[A-Za-z0-9.~_-]{32,160}',token)
            or not isinstance(username,str) or not username.isascii() or not 1<=len(username)<=256):
        raise ValueError('Configure a relay webhook bearer token and its SMTP username.')
    authorization = 'Bearer '+token

    async def received(request):
        supplied = request.headers.getall('Authorization',[])
        if len(supplied)!=1 or not supplied[0].isascii() or not hmac.compare_digest(supplied[0],authorization):
            raise web.HTTPForbidden()
        if request.content_type!='application/json':
            raise web.HTTPUnsupportedMediaType()
        if request.content_length is not None and request.content_length>MAX_NOTIFICATION:
            raise web.HTTPRequestEntityTooLarge(max_size=MAX_NOTIFICATION,actual_size=request.content_length)
        raw = bytearray()
        async for chunk in request.content.iter_chunked(8192):
            raw.extend(chunk)
            if len(raw)>MAX_NOTIFICATION:
                raise web.HTTPRequestEntityTooLarge(max_size=MAX_NOTIFICATION,actual_size=len(raw))
        try:
            notification = parse_json(raw)
            event = notification.get('event')
            tags = [value for key,value in notification.items() if key.lower()==RELAY_HEADER.lower()]
            if event not in ('bounce','delivered') or not tags:
                return web.Response(status=204)
            if notification.get('auth')!=username or len(tags)!=1:
                raise web.HTTPForbidden()
            identifiers = [notification.get(key) for key in ('id','email_id')]
            if any(not ((isinstance(value,str) and 1<=len(value)<=256) or
                        (type(value) is int and 0<=value<2**64)) for value in identifiers):
                raise BillingError('The relay notification is missing its event identity.')
            evidence = 'smtp2go:'+sha256(wire(identifiers)).hexdigest()
            outcome = 'bounce' if event=='bounce' else 'recipient-server-accepted'
            await asyncio.to_thread(billing.record_provider_result,tags[0],notification.get('rcpt'),outcome,evidence)
        except BillingError as error:
            failure = {403:web.HTTPForbidden,409:web.HTTPConflict,422:web.HTTPUnprocessableEntity,
                       503:web.HTTPServiceUnavailable}.get(error.status,web.HTTPBadGateway)
            raise failure() from None
        return web.Response(status=204)

    app.router.add_post(PATH,received)
