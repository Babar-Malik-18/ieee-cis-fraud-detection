<?php

declare(strict_types=1);

namespace FraudApi\Tests\Unit;

use FraudApi\Http\JsonResponse;
use FraudApi\Http\Request;
use FraudApi\Http\Router;
use PHPUnit\Framework\TestCase;

final class RouterTest extends TestCase
{
    private Router $router;

    protected function setUp(): void
    {
        $this->router = new Router();
        $this->router->add('GET', '/api/items', fn (): JsonResponse => new JsonResponse(200, ['list' => true]));
        $this->router->add('GET', '/api/items/{id}', fn (Request $r, array $p): JsonResponse => new JsonResponse(200, ['id' => $p['id']]));
    }

    public function testDispatchesStaticRoute(): void
    {
        $response = $this->router->dispatch(new Request('GET', '/api/items'));
        self::assertSame(200, $response->status);
        self::assertSame(['list' => true], $response->body);
    }

    public function testExtractsNumericPlaceholder(): void
    {
        $response = $this->router->dispatch(new Request('GET', '/api/items/42/'));
        self::assertSame(['id' => '42'], $response->body);
    }

    public function testNonNumericPlaceholderIsNotFound(): void
    {
        self::assertSame(404, $this->router->dispatch(new Request('GET', '/api/items/abc'))->status);
    }

    public function testWrongMethodReturns405WithAllowHeader(): void
    {
        $response = $this->router->dispatch(new Request('DELETE', '/api/items'));
        self::assertSame(405, $response->status);
        self::assertSame('GET', $response->headers()['Allow']);
    }
}
