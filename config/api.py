"""Shared response envelope.

The project historically mixed {"code", "data"}, {"code", "message"} and raw
DRF payloads. New code goes through these helpers; existing endpoints keep
their shape for backward compatibility with the front-end.
"""
from rest_framework.response import Response
from rest_framework import status as http_status


def ok(data=None, message=None, http=200, **extra):
    body = {'code': 200}
    if data is not None:
        body['data'] = data
    if message:
        body['message'] = message
    body.update(extra)
    return Response(body, status=http)


def created(data=None, message=None, **extra):
    return ok(data=data, message=message, http=http_status.HTTP_201_CREATED, **extra)


def fail(message, http=400, errors=None, **extra):
    body = {'code': http, 'message': message}
    if errors:
        body['errors'] = errors
    body.update(extra)
    return Response(body, status=http)


def first_error(errors):
    """Return the first human readable DRF validation error."""
    for field in errors:
        msgs = errors[field]
        if isinstance(msgs, (list, tuple)) and msgs:
            return str(msgs[0])
        if isinstance(msgs, dict):
            return first_error(msgs)
        return str(msgs)
    return ''
