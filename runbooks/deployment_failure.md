# Deployment Failure Runbook

Possible causes:
- Container health checks failing (misconfigured port, crash on boot, database down)
- Missing configuration/environment variables
- Image pull errors (incorrect credentials, tag does not exist)
- Dependency connection timeout

Investigation:
1. Inspect container boot logs (stdout/stderr) for runtime exceptions.
2. Verify container port mappings and health check endpoints.
3. Check ECS tasks, Kubernetes events, or App Runner logs.
4. Test connectivity to downstream services (databases, cache, APIs).

Typical remediation:
- Roll back to the previous stable release.
- Update environment variables or secrets.
- Fix application startup bugs or database connection parameters.
- Adjust health check grace period or parameters.
