(how-it-works)=

# How python-epo-ops-client works

A service call flows through request formatting, token authentication,
middleware processing, and OPS response handling before returning a
`requests.Response`.

## Request lifecycle

1. A `Client` method such as `published_data` or `family` builds an OPS URL
   from the service name, reference type, identifier model, endpoint, and
   constituents. Request payloads use the identifier model's API representation.
2. The client obtains an access token from the OPS token endpoint using HTTP
   Basic authentication with the consumer key and secret and the
   `client_credentials` grant type. Tokens are renewed automatically when they
   expire.
3. The request passes through each middleware in `client.middlewares` in order.
   Each middleware's `process_request` method can inspect or modify the request
   or supply a cached response.
4. If no middleware supplied a response, the client sends the HTTP request to
   the OPS service with a Bearer token and the configured `Accept` header.
5. Responses pass through the middleware list in reverse order so each
   middleware's `process_response` method can inspect or cache the response.
6. The client checks for an expired token, raises specific quota exceptions
   when OPS rejects a request because of quota limits, and raises
   `requests.HTTPError` for non-success responses when `raise_for_status` is
   enabled.

## Authentication and token renewal

The client requests a token from the OPS authentication endpoint with the
`client_credentials` grant type. If OPS responds with HTTP 400 and an
`invalid_access_token` message, the client acquires a new token and retries the
request. Each such response triggers another renewal and retry, so there is no
fixed retry limit.

The retry does not preserve original request options: a `family` request,
which normally uses GET, is retried as POST, and an image retry drops the
`Accept` header override used for the image format.

## Quota and HTTP errors

OPS reports individual per-hour and registered per-week quota limits with a
rejection reason header. The client converts those responses into
`IndividualQuotaPerHourExceeded` and `RegisteredQuotaPerWeekExceeded`, both
subclasses of `requests.HTTPError` defined in `epo_ops.exceptions`.

OPS also rejects requests with the reason `ThrottlingControlQuota` when it is
overloaded. Its `X-Throttling-Control` header then marks the affected services
black, which means suspended for this client. The client raises
`ThrottlingControlQuotaExceeded`, another `requests.HTTPError` subclass. Unlike
the two quota limits, this rejection is temporary: back off and retry. The
`Throttler` middleware records the `X-Throttling-Control` header before the
exception is raised, so its next request waits for the suspension to end.

Quota and throttling exceptions are raised even when `raise_for_status` is false, because the
quota check runs before that flag is consulted.

All other non-success responses raise `requests.HTTPError` when
`raise_for_status` is true. Pass `raise_for_status=False` to inspect the
response status yourself. For an HTTP 400 response with a non-XML body,
`_check_for_expired_token` raises `xml.etree.ElementTree.ParseError` before
`raise_for_status` is consulted, including when the flag is false.

## Middleware ordering

Requests are processed in the order middlewares are listed on the client, and
responses are processed in reverse order. Caching middleware should usually be
first so a cache hit can short-circuit the request and throttling logic. See
{ref}`Middlewares <middlewares>` for details.

## Response payloads

The client returns the OPS response body unchanged as a `requests.Response`.
It does not parse XML or JSON payloads for you. Use your preferred XML or JSON
parser on `response.text` or `response.content`.

When `accept_type` is `"xml"` (the default), requests ask for
`application/xml`. Pass another value such as `"json"` to request a different
OPS media type.
