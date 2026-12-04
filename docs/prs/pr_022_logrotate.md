# 2026-12-03-logrotate

Adds rotation for the Redis log file, which grows without limit in most setups of the role until someone deletes it or the disk fills.

## 🎯 Problem

The role has pointed Redis at `redis_logfile` since its first commits in January 2024, but never installed a logrotate rule for it. Rotation depended on the rule that the distro package ships. On Ubuntu, that rule matches a different file name. After a source install, there's no rule at all. On RHEL and Rocky Linux, the rule works only while the file stays in `/var/log/redis`.

---

## 👀 What changes for users

On its next run, the role installs logrotate and a rule that rotates the Redis log weekly and keeps 12 compressed files, about three months. Redis keeps running and continues in a new file after each rotation. `redis_logrotate_enabled`, `redis_logrotate_frequency`, and `redis_logrotate_rotate` control the rule.

---

## 💥 Impact

* **Who is affected**: every host the role manages, including hosts where Redis is already installed. The run doesn't restart Redis. A host that also runs Redis Sentinel from the RHEL or Rocky Linux package stops rotating `/var/log/redis/sentinel.log`, which the package's rule covered.
* **Who is not affected**: playbooks that set `redis_logrotate_enabled: false`. The role then doesn't install or change any rule.
* **Conditions**: logrotate runs from `logrotate.timer` on Ubuntu and RHEL 9, and from cron on RHEL 8. The role installs logrotate but doesn't manage that schedule.

---

## 🔧 Implementation notes

* The rule file is named after the service: `redis-server`, `redis`, or `redis_<port>`. For a package install, that's the package's own rule file, so the role's rule replaces it. Two rules for one file make logrotate report an error and skip the second. Package upgrades keep the changed file, as they already do for `redis.conf`.
* Redis opens its log file for each line it writes, so the rule only renames the file: no `copytruncate`, which can lose lines, and no signal.
* `su redis redis`: the Redis user owns the log folder, and rotating as root in a folder that another user can write to invites symlink attacks.
* Setting `redis_logrotate_enabled: false` later leaves the role's rule in place. For a package install, deleting it would leave the log with no rule at all.

---

## 📌 Related issues

Closes #21
