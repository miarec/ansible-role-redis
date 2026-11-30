# 2026-11-29-tcp-keepalive-default

Fixes a medium-severity bug that makes Redis close healthy client connections after a network pause of about 4 seconds.

## 🎯 Problem

The role sets `tcp-keepalive 1` by default. Redis then probes every idle client connection after 1 second, repeats the probe every second, and closes the connection after 3 unanswered probes. A network pause of about 4 seconds, such as a failover, a live migration or a short routing change, is enough to drop connections that would otherwise recover. Long-lived clients, such as Celery workers and Pub/Sub subscribers, see connection resets and have to reconnect.

---

## 👀 What changes for users

The default of `redis_tcp_keepalive` is now 300 seconds, the Redis default. Redis sends the first probe after 300 idle seconds, then one every 100 seconds, and closes a connection after 3 unanswered probes. A dead client is detected in about 10 minutes instead of about 4 seconds.

Playbooks that set `redis_tcp_keepalive` themselves are unchanged.

---

## 🐛 Bug details

* **Severity**: medium. Connections drop only when the network pauses, clients usually reconnect, and setting `redis_tcp_keepalive` in the playbook works around it.
* **Symptom**: clients report reset or closed Redis connections after a short network interruption, although the Redis server and the client hosts stayed up. Every idle connection also carries a keepalive probe each second.
* **Exposure**: the default has been 1 since commit 3cdf505 on 2024-01-08, the commit that added the variable. The repository has no release tags, so every checkout since then has it.

---

## 💥 Impact

* **Who is affected**: every deployment that doesn't set `redis_tcp_keepalive`, on the next run of the role. The role rewrites `redis.conf` and restarts Redis to apply the new value.
* **Who is not affected**: deployments that already set the variable.
* **Conditions**: none beyond using the default.

---

## 🔧 Implementation notes

* Redis derives all three kernel settings from this one value: `TCP_KEEPIDLE` is the value, `TCP_KEEPINTVL` is a third of it with a minimum of 1 second, and `TCP_KEEPCNT` is 3. With a value of 1, that's 1 second idle, then 3 probes 1 second apart.
* 300 seconds is close to the 350-second idle timeout of AWS Network Load Balancer and NAT Gateway, and above the 4-minute default of Azure Load Balancer. Deployments behind such a device need a lower value. The ansible-miarec playbooks set 60 in their own variables for that reason, and a general-purpose role keeps the upstream default.
* The change has no new Molecule check. The scenarios don't assert on other `redis.conf` defaults either.
