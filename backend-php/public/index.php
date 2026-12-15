<?php

declare(strict_types=1);

use FraudApi\Application;
use FraudApi\Http\JsonResponse;
use FraudApi\Http\Request;

require dirname(__DIR__) . '/vendor/autoload.php';

try {
    $app = Application::fromEnvironment();
    $app->handle(Request::fromGlobals())->send();
} catch (\Throwable $e) {
    error_log('[backend-php] bootstrap failure: ' . $e->getMessage());
    JsonResponse::error(503, 'Service unavailable.')->send();
}
