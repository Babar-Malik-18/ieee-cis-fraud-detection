<?php

declare(strict_types=1);

namespace FraudApi\Http;

/**
 * Minimal method + path router supporting `{name}` placeholders (digits only).
 */
final class Router
{
    /** @var list<array{method: string, regex: string, handler: callable(Request, array<string, string>): JsonResponse}> */
    private array $routes = [];

    /**
     * @param callable(Request, array<string, string>): JsonResponse $handler
     */
    public function add(string $method, string $pattern, callable $handler): void
    {
        $regex = '#^' . preg_replace('/\{(\w+)\}/', '(?P<$1>\d+)', rtrim($pattern, '/')) . '/?$#';
        $this->routes[] = ['method' => strtoupper($method), 'regex' => $regex, 'handler' => $handler];
    }

    public function dispatch(Request $request): JsonResponse
    {
        $allowed = [];
        foreach ($this->routes as $route) {
            if (!preg_match($route['regex'], $request->path, $matches)) {
                continue;
            }
            if ($route['method'] !== $request->method) {
                $allowed[] = $route['method'];
                continue;
            }
            $params = [];
            foreach ($matches as $key => $value) {
                if (is_string($key)) {
                    $params[$key] = $value;
                }
            }

            return ($route['handler'])($request, $params);
        }

        if ($allowed !== []) {
            return JsonResponse::error(405, 'Method not allowed on this endpoint.')
                ->withHeader('Allow', implode(', ', array_unique($allowed)));
        }

        return JsonResponse::error(404, 'Endpoint not found.');
    }
}
