# Monitoring

Monitoring is optional and does not gate deployments.

## Homelab: Prometheus, Node Exporter and Grafana

On Debian, install Docker Compose if needed, create a unique `GF_SECURITY_ADMIN_PASSWORD` in a private `.env`, then run:

```sh
docker compose config --quiet
docker compose up -d
docker compose ps
```

Prometheus scrapes Node Exporter on loopback. Grafana is at `http://127.0.0.1:3001`; Prometheus is at `http://127.0.0.1:9090`. The default bind is loopback. To reach Grafana from NetBird, set `GRAFANA_BIND_ADDRESS` to the homelab NetBird IP and apply a separate firewall rule limited to the trusted VPN interface/range. Do not make either service public. The provisioned Grafana dashboard shows CPU, memory, disk, network and exporter availability. Stop the optional services with `docker compose down`.

## AWS application host

The Terraform EC2 user data configures CloudWatch Agent to publish CPU, memory, disk and network metrics under the `HYBRIDOPS/EC2` namespace and send host/deployment logs to `/hybridops/deployments`. Docker sends application logs to `/hybridops/application`. Log groups retain 14 days. The AWS console's CloudWatch Metrics and Logs pages are the configured view for EC2. EC2 status checks indicate host availability; Jenkins also records an HTTP health check for the application after a deployment.

The homelab Prometheus does not scrape public EC2 port 9100. This keeps Node Exporter private. CloudWatch provides the AWS-host metrics without exposing a metrics listener on the Internet. Monitoring access is optional and uses the AWS console permissions already assigned to an operator.
