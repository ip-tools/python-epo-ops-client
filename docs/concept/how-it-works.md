(how-it-works)=

# How python-epo-ops-client works

:::{div} sd-text-muted
Follow an OPS request from client method to authenticated response.
:::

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
request once. If OPS rejects the new token too, the client handles that response
like any other HTTP 400 error.

The retry repeats the original request with the new token. It keeps the HTTP
method, the search range, and the image format.

## Quota, throttling, and HTTP errors

OPS rejects requests with a rejection reason header when a quota limit is
reached or when OPS is overloaded. The client converts those responses into
three exceptions, all subclasses of `requests.HTTPError` defined in
`epo_ops.exceptions`: `IndividualQuotaPerHourExceeded`,
`RegisteredQuotaPerWeekExceeded`, and `ThrottlingControlQuotaExceeded`.

The first two report the individual per-hour and registered per-week quota
limits. OPS uses the reason `ThrottlingControlQuota` when it is overloaded. Its
`X-Throttling-Control` header then marks the affected services black, which
means suspended for this client. Unlike the two quota limits, this rejection
is temporary: back off and retry. The `Throttler` middleware records the
`X-Throttling-Control` header before the exception is raised. A later request
to a black service waits only if OPS also sent a `Retry-After` header. A
request to any other service still waits its usual per-minute delay. See
{ref}`Throttler <throttler>` for details.

Quota and throttling exceptions are raised even when `raise_for_status` is
false, because the rejection check runs before that flag is consulted.

All other non-success responses raise `requests.HTTPError` when
`raise_for_status` is true. Pass `raise_for_status=False` to inspect the
response status yourself. When the first attempt gets an HTTP 400 response with
a non-XML body, `_is_token_expired` raises `xml.etree.ElementTree.ParseError`
before `raise_for_status` is consulted, including when the flag is false. The
client does not parse the response to the retry, so that response follows
`raise_for_status`.

## Middleware ordering

Requests are processed in the order middlewares are listed on the client, and
responses are processed in reverse order. Caching middleware should usually be
first so a cache hit can short-circuit the request and throttling logic. See
{ref}`Middleware <middleware>` for details.

## Response payloads

The client returns the OPS response body unchanged as a `requests.Response`.
It does not parse XML or JSON payloads for you. Use your preferred XML or JSON
parser on `response.text` or `response.content`.

When `accept_type` is `"xml"` (the default), requests ask for
`application/xml`. Pass another value such as `"json"` to request a different
OPS media type.
