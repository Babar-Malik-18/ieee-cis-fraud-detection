<?php

declare(strict_types=1);

namespace FraudApi;

use FraudApi\Database\Database;
use FraudApi\Http\Cors;
use FraudApi\Http\HttpException;
use FraudApi\Http\IpAddress;
use FraudApi\Http\JsonResponse;
use FraudApi\Http\Request;
use FraudApi\Http\Router;
use FraudApi\Repository\LoginThrottle;
use FraudApi\Repository\PredictionRepository;
use FraudApi\Repository\TokenRepository;
use FraudApi\Repository\TransactionRepository;
use FraudApi\Repository\UserRepository;
use FraudApi\Service\AuthService;
use FraudApi\Service\FeatureValidator;
use FraudApi\Service\HttpMlClient;
use FraudApi\Service\MlClientInterface;
use FraudApi\Service\MlServiceException;
use PDO;

/**
 * Wires the REST API: routes, CORS, error handling and dependencies.
 *
 * Endpoints (all prefixed with /api):
 *   GET   /health                     service + database + ML service status
 *   POST  /auth/register              create analyst account, returns bearer token
 *   POST  /auth/login                 returns bearer token
 *   GET   /auth/me                    current user              (auth)
 *   POST  /auth/logout                revoke token              (auth)
 *   GET   /transactions               paginated catalog (?page, per_page, label, q)
 *   GET   /transactions/{id}          catalog record with all model features
 *   POST  /predictions                run ML inference & store the result   (auth)
 *   GET   /predictions                current user's prediction history     (auth)
 *   GET   /predictions/{id}           stored prediction with full result    (auth)
 *   PATCH /predictions/{id}/decision  analyst decision on a result          (auth)
 *   GET   /stats                      dashboard counters                    (auth)
 */
final class Application
{
    private readonly Router $router;
    private readonly Cors $cors;
    private readonly AuthService $auth;
    private readonly TransactionRepository $transactions;
    private readonly PredictionRepository $predictions;
    private readonly FeatureValidator $validator;

    public function __construct(
        private readonly Config $config,
        private readonly PDO $pdo,
        private readonly MlClientInterface $ml,
    ) {
        $this->cors = new Cors($config->corsAllowedOrigins);
        $this->auth = new AuthService(new UserRepository($pdo), new TokenRepository($pdo), new LoginThrottle($pdo), $config->tokenTtlHours);
        $this->transactions = new TransactionRepository($pdo);
        $this->predictions = new PredictionRepository($pdo);
        $this->validator = new FeatureValidator();
        $this->router = new Router();
        $this->registerRoutes();
    }

    public static function fromEnvironment(): self
    {
        $config = Config::fromEnvironment();
        $pdo = Database::connect($config->dbPath);
        Database::migrate($pdo);
        Database::seedCatalog($pdo, $config->catalogSeedPath);

        return new self($config, $pdo, new HttpMlClient($config->mlServiceUrl, $config->mlTimeoutSeconds));
    }

    public function handle(Request $request): JsonResponse
    {
        if (
            $this->config->appEnv === 'production'
            && $request->header('x-real-ip') !== null
            && !IpAddress::inAny($request->remoteAddr, $this->config->trustedProxies)
        ) {
            error_log('[backend-php] WARNING: X-Real-IP received from untrusted peer ' . $request->remoteAddr
                . ' - set TRUSTED_PROXIES to the reverse proxy address or login rate limits become shared.');
        }

        if ($this->cors->isPreflight($request)) {
            return $this->cors->preflight($request);
        }

        try {
            $response = $this->router->dispatch($request);
        } catch (HttpException $e) {
            $response = $e->toResponse();
        } catch (MlServiceException $e) {
            $response = JsonResponse::error(502, 'Research inference service error: ' . $e->getMessage());
        } catch (\Throwable $e) {
            error_log('[backend-php] ' . $e::class . ': ' . $e->getMessage());
            $response = JsonResponse::error(500, 'Internal server error.');
        }

        return $this->cors->apply($request, $response)->withHeader('X-Content-Type-Options', 'nosniff');
    }

    private function registerRoutes(): void
    {
        $r = $this->router;

        $r->add('GET', '/api/health', fn (): JsonResponse => $this->health());
        $r->add('GET', '/api', fn (): JsonResponse => $this->health());

        $r->add('POST', '/api/auth/register', fn (Request $req): JsonResponse => new JsonResponse(201, $this->auth->register($req->json())));
        $r->add('POST', '/api/auth/login', fn (Request $req): JsonResponse => new JsonResponse(200, $this->auth->login($req->json(), $req->clientIp($this->config->trustedProxies))));
        $r->add('GET', '/api/auth/me', fn (Request $req): JsonResponse => new JsonResponse(200, ['user' => $this->auth->requireUser($req)]));
        $r->add('POST', '/api/auth/logout', function (Request $req): JsonResponse {
            $this->auth->requireUser($req);
            $this->auth->logout($req);

            return new JsonResponse(204, null);
        });

        $r->add('GET', '/api/transactions', fn (Request $req): JsonResponse => $this->listTransactions($req));
        $r->add('GET', '/api/transactions/{id}', function (Request $req, array $p): JsonResponse {
            $record = $this->transactions->find((int) $p['id']);
            if ($record === null) {
                throw new HttpException(404, 'Transaction not found.');
            }

            return new JsonResponse(200, ['data' => $record]);
        });

        $r->add('POST', '/api/predictions', fn (Request $req): JsonResponse => $this->createPrediction($req));
        $r->add('GET', '/api/predictions', fn (Request $req): JsonResponse => $this->listPredictions($req));
        $r->add('GET', '/api/predictions/{id}', function (Request $req, array $p): JsonResponse {
            $user = $this->auth->requireUser($req);
            $record = $this->predictions->findForUser((int) $p['id'], $user['id']);
            if ($record === null) {
                throw new HttpException(404, 'Prediction not found.');
            }

            return new JsonResponse(200, ['data' => $record]);
        });
        $r->add('PATCH', '/api/predictions/{id}/decision', fn (Request $req, array $p): JsonResponse => $this->decide($req, (int) $p['id']));

        $r->add('GET', '/api/stats', function (Request $req): JsonResponse {
            $user = $this->auth->requireUser($req);

            return new JsonResponse(200, [
                'catalog' => $this->transactions->stats(),
                'predictions' => $this->predictions->statsForUser($user['id']),
            ]);
        });
    }

    private function health(): JsonResponse
    {
        $database = 'ok';
        try {
            $this->pdo->query('SELECT 1');
        } catch (\Throwable) {
            $database = 'error';
        }

        try {
            $ml = $this->ml->health();
            $mlStatus = [
                'status' => $ml['status'] ?? 'unknown',
                'model_loaded' => (bool) ($ml['model_loaded'] ?? false),
                'model_type' => $ml['model_type'] ?? null,
                'features_count' => $ml['features_count'] ?? null,
            ];
        } catch (MlServiceException $e) {
            $mlStatus = ['status' => 'offline', 'model_loaded' => false, 'error' => $e->getMessage()];
        }

        $healthy = $database === 'ok' && $mlStatus['model_loaded'] === true;

        return new JsonResponse(200, [
            'status' => $healthy ? 'ok' : 'degraded',
            'service' => 'IEEE-CIS Fraud Detection PHP API',
            'version' => $this->config->appVersion,
            'php_version' => PHP_VERSION,
            'database' => $database,
            'catalog_records' => $this->transactions->stats()['total'],
            'ml_service' => $mlStatus,
        ]);
    }

    private function listPredictions(Request $req): JsonResponse
    {
        $user = $this->auth->requireUser($req);
        $prediction = $req->query['prediction'] ?? 'all';
        if (!in_array($prediction, ['all', 'fraud', 'authentic'], true)) {
            throw new HttpException(422, 'prediction must be one of: all, fraud, authentic.');
        }
        $decision = $req->query['decision'] ?? 'all';
        if (!in_array($decision, ['all', 'pending', 'decided'], true)) {
            throw new HttpException(422, 'decision must be one of: all, pending, decided.');
        }

        return new JsonResponse(200, $this->predictions->paginateForUser(
            $user['id'],
            $req->queryInt('page', 1, 1, 100_000),
            $req->queryInt('per_page', 10, 1, 100),
            $prediction,
            $decision,
        ));
    }

    private function listTransactions(Request $req): JsonResponse
    {
        $label = $req->query['label'] ?? 'all';
        if (!in_array($label, ['all', 'fraud', 'authentic'], true)) {
            throw new HttpException(422, 'label must be one of: all, fraud, authentic.');
        }
        $q = $req->query['q'] ?? '';
        $transactionId = preg_match('/^\d{1,10}$/', $q) ? (int) $q : null;

        return new JsonResponse(200, $this->transactions->paginate(
            $req->queryInt('page', 1, 1, 10_000),
            $req->queryInt('per_page', 20, 1, 100),
            $label,
            $transactionId,
        ));
    }

    private function createPrediction(Request $req): JsonResponse
    {
        $user = $this->auth->requireUser($req);
        $body = $req->json();

        $transactionRef = null;
        if (array_key_exists('transaction_ref', $body) && $body['transaction_ref'] !== null) {
            if (!is_int($body['transaction_ref'])) {
                throw new HttpException(422, 'transaction_ref must be an integer catalog id.');
            }
            $record = $this->transactions->find($body['transaction_ref']);
            if ($record === null) {
                throw new HttpException(404, 'Referenced catalog transaction not found.');
            }
            $transactionRef = $body['transaction_ref'];
            $body['features'] ??= $record['features'];
        }

        $features = $this->validator->validate($body['features'] ?? null);
        $result = $this->ml->predict($features);
        if (!isset($result['prediction'], $result['fraud_probability'], $result['risk_level'])) {
            throw new MlServiceException('ML inference service returned an incomplete result.');
        }

        $stored = $this->predictions->create($user['id'], $transactionRef, $features, $result);

        return new JsonResponse(201, ['data' => $stored]);
    }

    private function decide(Request $req, int $id): JsonResponse
    {
        $user = $this->auth->requireUser($req);
        $body = $req->json();
        $decision = is_string($body['decision'] ?? null) ? strtoupper($body['decision']) : '';
        if (!in_array($decision, PredictionRepository::DECISIONS, true)) {
            throw new HttpException(422, 'decision must be one of: ' . implode(', ', PredictionRepository::DECISIONS) . '.');
        }
        $note = is_string($body['note'] ?? null) ? mb_substr(trim($body['note']), 0, 500) : null;

        if (!$this->predictions->decide($id, $user['id'], $decision, $note === '' ? null : $note)) {
            throw new HttpException(404, 'Prediction not found.');
        }

        return new JsonResponse(200, ['data' => $this->predictions->findForUser($id, $user['id'])]);
    }
}
