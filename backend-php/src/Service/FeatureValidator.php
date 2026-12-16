<?php

declare(strict_types=1);

namespace FraudApi\Service;

use FraudApi\Http\HttpException;

/**
 * Sanitises the transaction feature payload before it is forwarded to the ML service.
 *
 * - Target-leakage columns (is_fraud, label, ...) are always stripped.
 * - Values must be scalars (number, string, boolean) or null.
 * - transaction_amt is mandatory and must be a non-negative number.
 */
final class FeatureValidator
{
    public const MAX_FEATURES = 200;
    private const FORBIDDEN = ['is_fraud', 'fraud', 'target', 'label'];

    /**
     * @param mixed $features
     *
     * @return array<string, scalar|null>
     */
    public function validate(mixed $features): array
    {
        if (!is_array($features) || $features === [] || array_is_list($features)) {
            throw new HttpException(422, 'Field "features" must be a non-empty JSON object.');
        }
        if (count($features) > self::MAX_FEATURES) {
            throw new HttpException(422, 'Too many feature fields supplied.');
        }

        $clean = [];
        $errors = [];
        foreach ($features as $name => $value) {
            $name = (string) $name;
            if (in_array(strtolower($name), self::FORBIDDEN, true)) {
                continue;
            }
            if (!preg_match('/^[A-Za-z][A-Za-z0-9_]{0,63}$/', $name)) {
                $errors[$name] = 'Invalid feature name.';
                continue;
            }
            if ($value !== null && !is_scalar($value)) {
                $errors[$name] = 'Feature values must be numbers, strings or null.';
                continue;
            }
            if (is_string($value) && mb_strlen($value) > 100) {
                $errors[$name] = 'Feature value too long.';
                continue;
            }
            $clean[$name] = $value;
        }

        $amount = $clean['transaction_amt'] ?? null;
        if (!is_numeric($amount) || (float) $amount < 0) {
            $errors['transaction_amt'] = 'transaction_amt is required and must be a non-negative number.';
        }

        if ($errors !== []) {
            throw new HttpException(422, 'Feature validation failed.', $errors);
        }

        return $clean;
    }
}
