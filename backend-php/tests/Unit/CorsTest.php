<?php

declare(strict_types=1);

namespace FraudApi\Tests\Unit;

use FraudApi\Http\Cors;
use FraudApi\Http\JsonResponse;
use FraudApi\Http\Request;
use PHPUnit\Framework\TestCase;

final class CorsTest extends TestCase
{
    public function testAllowedOriginIsEchoed(): void
    {
        $cors = new Cors(['http://localhost:4200']);
        $request = new Request('GET', '/api/health', [], ['origin' => 'http://localhost:4200']);
        $headers = $cors->apply($request, new JsonResponse())->headers();

        self::assertSame('http://localhost:4200', $headers['Access-Control-Allow-Origin']);
        self::assertSame('Origin', $headers['Vary']);
    }

    public function testUnknownOriginGetsNoCorsHeaders(): void
    {
        $cors = new Cors(['http://localhost:4200']);
        $request = new Request('GET', '/api/health', [], ['origin' => 'https://evil.example']);

        self::assertArrayNotHasKey('Access-Control-Allow-Origin', $cors->apply($request, new JsonResponse())->headers());
    }

    public function testWildcardAllowsAnyOrigin(): void
    {
        $cors = new Cors(['*']);
        $request = new Request('GET', '/', [], ['origin' => 'http://1.2.3.4']);

        self::assertSame('*', $cors->apply($request, new JsonResponse())->headers()['Access-Control-Allow-Origin']);
    }

    public function testPreflightAdvertisesMethodsAndHeaders(): void
    {
        $cors = new Cors(['http://localhost:4200']);
        $request = new Request('OPTIONS', '/api/predictions', [], [
            'origin' => 'http://localhost:4200',
            'access-control-request-method' => 'POST',
        ]);

        self::assertTrue($cors->isPreflight($request));
        $response = $cors->preflight($request);
        self::assertSame(204, $response->status);
        self::assertStringContainsString('Authorization', $response->headers()['Access-Control-Allow-Headers']);
        self::assertStringContainsString('PATCH', $response->headers()['Access-Control-Allow-Methods']);
    }
}
