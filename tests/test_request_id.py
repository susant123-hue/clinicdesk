import logging
import re

import pytest
from django.http import HttpResponse
from django.test import RequestFactory

from config.middleware import (
    RequestIDFilter,
    RequestIDMiddleware,
    request_id_context,
)


def test_valid_request_id_is_preserved():
    request = RequestFactory().get(
        "/",
        HTTP_X_REQUEST_ID="request-123",
    )
    middleware = RequestIDMiddleware(lambda request: HttpResponse("OK"))

    response = middleware(request)

    assert response["X-Request-ID"] == "request-123"


@pytest.mark.parametrize(
    "invalid_id",
    [
        "bad id",
        "invalid!",
        "x" * 65,
    ],
)
def test_invalid_request_id_is_replaced(invalid_id):
    request = RequestFactory().get(
        "/",
        HTTP_X_REQUEST_ID=invalid_id,
    )
    middleware = RequestIDMiddleware(lambda request: HttpResponse("OK"))

    response = middleware(request)

    generated_id = response["X-Request-ID"]
    assert generated_id != invalid_id
    assert re.fullmatch(r"[a-f0-9]{32}", generated_id)


def test_response_always_contains_request_id():
    request = RequestFactory().get("/")
    middleware = RequestIDMiddleware(lambda request: HttpResponse("OK"))

    response = middleware(request)

    assert "X-Request-ID" in response
    assert response["X-Request-ID"]


def test_request_id_is_added_to_log_record(caplog):
    request_id_filter = RequestIDFilter()
    caplog.handler.addFilter(request_id_filter)
    caplog.set_level(logging.INFO)

    def get_response(request):
        logging.getLogger("request_id_test").info("Request received")
        return HttpResponse("OK")

    request = RequestFactory().get(
        "/",
        HTTP_X_REQUEST_ID="request-456",
    )

    try:
        RequestIDMiddleware(get_response)(request)
        record = next(
            record for record in caplog.records if record.name == "request_id_test"
        )
        assert record.request_id == "request-456"
    finally:
        caplog.handler.removeFilter(request_id_filter)


def test_request_context_is_reset_after_response():
    def get_response(request):
        assert request_id_context.get() == "request-789"
        return HttpResponse("OK")

    request = RequestFactory().get(
        "/",
        HTTP_X_REQUEST_ID="request-789",
    )

    RequestIDMiddleware(get_response)(request)

    assert request_id_context.get() == ""


def test_request_context_is_reset_after_exception():
    def get_response(request):
        assert request_id_context.get() == "request-error"
        raise RuntimeError("Test exception")

    request = RequestFactory().get(
        "/",
        HTTP_X_REQUEST_ID="request-error",
    )

    with pytest.raises(RuntimeError, match="Test exception"):
        RequestIDMiddleware(get_response)(request)

    assert request_id_context.get() == ""
