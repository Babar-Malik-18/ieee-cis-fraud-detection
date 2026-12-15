<?php

declare(strict_types=1);

namespace FraudApi\Http;

/**
 * Cross-Origin Resource Sharing policy for the Angular UI.
 *
 * Only origins listed in CORS_ALLOWED_ORIGINS are echoed back; "*" allows any origin.
 */
final class Cors
{
    /**
     * @param list<string> $allowedOrigins
     */
    public function __construct(private readonly array $allowedOrigins)
    {
    }

    public function isPreflight(Request $request): bool
    {
        return $request->method === 'OPTIONS' && $request->header('access-control-request-method') !== null;
    }

    public function preflight(Request $request): JsonResponse
    {
        return $this->apply($request, new JsonResponse(204, null))
            ->withHeader('Access-Control-Allow-Methods', 'GET, POST, PATCH, OPTIONS')
            ->withHeader('Access-Control-Allow-Headers', 'Authorization, Content-Type')
            ->withHeader('Access-Control-Max-Age', '600');
    }

    public function apply(Request $request, JsonResponse $response): JsonResponse
    {
        $origin = $request->header('origin');
        if ($origin === null || !$this->isAllowed($origin)) {
            return $response;
        }

        return $response
            ->withHeader('Access-Control-Allow-Origin', in_array('*', $this->allowedOrigins, true) ? '*' : $origin)
            ->withHeader('Vary', 'Origin');
    }

    public function isAllowed(string $origin): bool
    {
        return in_array('*', $this->allowedOrigins, true) || in_array($origin, $this->allowedOrigins, true);
    }
}
