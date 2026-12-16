<?php

declare(strict_types=1);

namespace FraudApi\Tests\Integration;

use FraudApi\Application;
use FraudApi\Config;
use FraudApi\Database\Database;
use FraudApi\Http\JsonResponse;
use FraudApi\Http\Request;
use FraudApi\Tests\Support\FakeMlClient;
use PHPUnit\Framework\TestCase;

/**
 * Exercises the full HTTP application (routing, auth, catalog, predictions, decisions)
 * against an in-memory SQLite database seeded with the real catalog CSV.
 */
final class ApiFlowTest extends TestCase
{
    private const SEED = __DIR__ . '/../../database/seed/transactions_catalog.csv';

    private Application $app;
    private FakeMlClient $ml;

    protected function setUp(): void
    {
        $pdo = Database::connect(':memory:');
        Database::migrate($pdo);
        Database::seedCatalog($pdo, self::SEED);
        $this->ml = new FakeMlClient();
        $config = new Config('9.9.9', 'test', ':memory:', 'http://unused', 5, ['http://localhost:4200'], 1, self::SEED);
        $this->app = new Application($config, $pdo, $this->ml);
    }

    public function testHealthReportsDatabaseCatalogAndMlService(): void
    {
        $body = $this->call('GET', '/api/health')->body;
        self::assertSame('ok', $body['status'] ?? null);
        self::assertSame('9.9.9', $body['version'] ?? null);
        self::assertSame(240, $body['catalog_records'] ?? null);
        self::assertTrue($body['ml_service']['model_loaded'] ?? false);
    }

    public function testHealthIsDegradedWhenMlServiceIsDown(): void
    {
        $this->ml->online = false;
        $body = $this->call('GET', '/api/health')->body;
        self::assertSame('degraded', $body['status'] ?? null);
        self::assertSame('offline', $body['ml_service']['status'] ?? null);
    }

    public function testCatalogPaginationFilteringAndDetail(): void
    {
        $page = $this->call('GET', '/api/transactions', null, null, ['label' => 'fraud', 'per_page' => '5']);
        self::assertSame(200, $page->status);
        self::assertCount(5, $page->body['data'] ?? []);
        self::assertSame(80, $page->body['meta']['total'] ?? null);
        foreach ($page->body['data'] ?? [] as $row) {
            self::assertSame('FRAUD', $row['label']);
        }

        $id = $page->body['data'][0]['id'] ?? 0;
        $detail = $this->call('GET', "/api/transactions/{$id}");
        self::assertSame(200, $detail->status);
        self::assertArrayHasKey('transaction_amt', $detail->body['data']['features'] ?? []);
        self::assertArrayNotHasKey('is_fraud', $detail->body['data']['features'] ?? []);

        self::assertSame(404, $this->call('GET', '/api/transactions/999999')->status);
        self::assertSame(422, $this->call('GET', '/api/transactions', null, null, ['label' => 'bogus'])->status);
    }

    public function testEndToEndAnalystWorkflow(): void
    {
        $register = $this->call('POST', '/api/auth/register', ['name' => 'Analyst', 'email' => 'analyst@example.com', 'password' => 'Str0ngPass!']);
        self::assertSame(201, $register->status);

        $login = $this->call('POST', '/api/auth/login', ['email' => 'analyst@example.com', 'password' => 'Str0ngPass!']);
        self::assertSame(200, $login->status);
        $token = (string) ($login->body['token'] ?? '');

        self::assertSame('analyst@example.com', $this->call('GET', '/api/auth/me', null, $token)->body['user']['email'] ?? null);

        // Manual feature submission
        $manual = $this->call('POST', '/api/predictions', ['features' => ['transaction_amt' => 950, 'card4' => 'visa', 'is_fraud' => 1]], $token);
        self::assertSame(201, $manual->status);
        self::assertSame('FRAUD', $manual->body['data']['prediction'] ?? null);
        self::assertSame('CRITICAL', $manual->body['data']['result']['risk_level'] ?? null);
        self::assertArrayNotHasKey('is_fraud', $this->ml->received[0], 'target label must never reach the model');

        // Catalog record submission
        $catalogId = $this->call('GET', '/api/transactions', null, null, ['per_page' => '1'])->body['data'][0]['id'] ?? 0;
        $fromCatalog = $this->call('POST', '/api/predictions', ['transaction_ref' => $catalogId], $token);
        self::assertSame(201, $fromCatalog->status);
        self::assertNotNull($fromCatalog->body['data']['ground_truth'] ?? null);

        // History + decision
        $history = $this->call('GET', '/api/predictions', null, $token);
        self::assertCount(2, $history->body['data'] ?? []);
        self::assertSame(2, $history->body['meta']['total'] ?? null);

        $predictionId = $manual->body['data']['id'] ?? 0;
        $decided = $this->call('PATCH', "/api/predictions/{$predictionId}/decision", ['decision' => 'blocked', 'note' => 'Confirmed with issuer'], $token);
        self::assertSame(200, $decided->status);
        self::assertSame('BLOCKED', $decided->body['data']['decision'] ?? null);
        self::assertSame(422, $this->call('PATCH', "/api/predictions/{$predictionId}/decision", ['decision' => 'maybe'], $token)->status);

        $stats = $this->call('GET', '/api/stats', null, $token)->body;
        self::assertSame(2, $stats['predictions']['total'] ?? null);
        self::assertSame(1, $stats['predictions']['decided'] ?? null);

        // Logout revokes the token
        self::assertSame(204, $this->call('POST', '/api/auth/logout', null, $token)->status);
        self::assertSame(401, $this->call('GET', '/api/predictions', null, $token)->status);
    }

    public function testPredictionHistoryIsPaginatedAndFilterable(): void
    {
        $token = $this->registerAndLogin('pager@example.com');
        for ($i = 1; $i <= 7; $i++) {
            $this->call('POST', '/api/predictions', ['features' => ['transaction_amt' => $i * 100]], $token);
        }

        $page1 = $this->call('GET', '/api/predictions', null, $token, ['per_page' => '3']);
        self::assertSame(200, $page1->status);
        self::assertCount(3, $page1->body['data'] ?? []);
        self::assertSame(['page' => 1, 'per_page' => 3, 'total' => 7, 'pages' => 3], $page1->body['meta'] ?? null);

        $page3 = $this->call('GET', '/api/predictions', null, $token, ['per_page' => '3', 'page' => '3']);
        self::assertCount(1, $page3->body['data'] ?? []);
        $ids = array_merge(
            array_column($page1->body['data'], 'id'),
            array_column($page3->body['data'], 'id'),
        );
        self::assertSame($ids, array_values(array_unique($ids)), 'pages must not overlap');

        $firstId = $page1->body['data'][0]['id'] ?? 0;
        $this->call('PATCH', "/api/predictions/{$firstId}/decision", ['decision' => 'APPROVED'], $token);
        self::assertSame(1, $this->call('GET', '/api/predictions', null, $token, ['decision' => 'decided'])->body['meta']['total'] ?? null);
        self::assertSame(6, $this->call('GET', '/api/predictions', null, $token, ['decision' => 'pending'])->body['meta']['total'] ?? null);
        self::assertSame(422, $this->call('GET', '/api/predictions', null, $token, ['decision' => 'maybe'])->status);
        self::assertSame(422, $this->call('GET', '/api/predictions', null, $token, ['prediction' => 'x'])->status);
    }

    public function testPredictionsRequireAuthentication(): void
    {
        self::assertSame(401, $this->call('POST', '/api/predictions', ['features' => ['transaction_amt' => 1]])->status);
        self::assertSame(401, $this->call('GET', '/api/predictions')->status);
    }

    public function testUsersCannotSeeEachOthersPredictions(): void
    {
        $a = (string) ($this->call('POST', '/api/auth/register', ['name' => 'A', 'email' => 'a@example.com', 'password' => 'password1'])->body['token'] ?? '');
        $b = (string) ($this->call('POST', '/api/auth/register', ['name' => 'B', 'email' => 'b@example.com', 'password' => 'password1'])->body['token'] ?? '');
        $id = $this->call('POST', '/api/predictions', ['features' => ['transaction_amt' => 10]], $a)->body['data']['id'] ?? 0;

        self::assertSame(200, $this->call('GET', "/api/predictions/{$id}", null, $a)->status);
        self::assertSame(404, $this->call('GET', "/api/predictions/{$id}", null, $b)->status);
    }

    public function testMlOutageMapsToBadGateway(): void
    {
        $token = (string) ($this->call('POST', '/api/auth/register', ['name' => 'A', 'email' => 'a@example.com', 'password' => 'password1'])->body['token'] ?? '');
        $this->ml->online = false;
        self::assertSame(502, $this->call('POST', '/api/predictions', ['features' => ['transaction_amt' => 10]], $token)->status);
    }

    public function testMalformedJsonAndCorsHeaders(): void
    {
        $request = new Request('POST', '/api/auth/login', [], ['origin' => 'http://localhost:4200'], '{not json');
        $response = $this->app->handle($request);
        self::assertSame(400, $response->status);
        self::assertSame('http://localhost:4200', $response->headers()['Access-Control-Allow-Origin'] ?? null);
    }

    private function registerAndLogin(string $email): string
    {
        return (string) ($this->call('POST', '/api/auth/register', ['name' => 'Analyst', 'email' => $email, 'password' => 'password1'])->body['token'] ?? '');
    }

    /**
     * @param array<string, mixed>|null $json
     * @param array<string, string>     $query
     */
    private function call(string $method, string $path, ?array $json = null, ?string $token = null, array $query = []): JsonResponse
    {
        $headers = ['content-type' => 'application/json'];
        if ($token !== null) {
            $headers['authorization'] = 'Bearer ' . $token;
        }

        return $this->app->handle(new Request($method, $path, $query, $headers, $json === null ? '' : (string) json_encode($json)));
    }
}
