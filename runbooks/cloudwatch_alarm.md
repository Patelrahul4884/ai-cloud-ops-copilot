# CloudWatch Alarm Runbook

Possible causes:
- Traffic spike/increased workload on the resource
- Resource leaks (e.g. memory leak, file descriptor leak)
- Application performance regression (infinite loop, slow database queries)

Investigation:
1. Check CloudWatch metrics for CPU, Memory, Disk, and Network I/O.
2. Review application log files on the instance.
3. Check deployment history to identify recent changes.
4. Review OS process usage using `top` or task manager.

Typical remediation:
- Scale out (add more instances to the Auto Scaling group).
- Roll back the recent application deployment.
- Upgrade the instance size (vertical scaling).
