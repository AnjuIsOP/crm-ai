# API Documentation

## Rate Limits by Tier
- Starter: 100 requests/minute
- Standard: 500 requests/minute
- Pro: 1,000 requests/minute
- Enterprise: Custom (up to 50,000 requests/minute)

## API v1 Deprecation
- API v1 sunset date: December 31, 2023
- All integrations must migrate to v2 before this date

## v2 Breaking Changes
- New auth header: X-API-Key replaced by Authorization: Bearer
- New required header: X-Workspace-ID
- Responses are now paginated (page, per_page, total)
- Webhook signatures now use HMAC-SHA256

## Migration Guide
- Full migration guide at: docs.platform.com/v2-migration
- Support available at: api-support@platform.com