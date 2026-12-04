"""Log rotation checks, shared by the default and install-from-source scenarios.

Both scenarios run the role with the default log rotation variables. The
rotation tests run logrotate on the role's rule alone, with a state file of
their own, so forced rotations don't depend on the distro's global settings,
such as dateext on RHEL, which names rotated files by date.
"""
import os

import testinfra.utils.ansible_runner

testinfra_hosts = testinfra.utils.ansible_runner.AnsibleRunner(
    os.environ['MOLECULE_INVENTORY_FILE']).get_hosts('all')

LOG_DIR = "/var/log/redis"
LOGFILE = f"{LOG_DIR}/redis.log"
REDIS_USER = "redis"
# The default of redis_logrotate_rotate.
ROTATE = 12


def service_name(host):
    """The Redis service, which also names the role's rule file."""
    if host.file("/opt/redis/bin/redis-server").exists:
        return "redis_6379"
    if host.system_info.distribution == "ubuntu":
        return "redis-server"
    return "redis"


def rule_path(host):
    return f"/etc/logrotate.d/{service_name(host)}"


def main_pid(host):
    return host.check_output(
        f"systemctl show --property MainPID --value {service_name(host)}")


def force_rotation(host, state_file):
    host.check_output(
        f"logrotate --force --state {state_file} {rule_path(host)}")


def write_log_line(host):
    """Make Redis write "DB saved on disk" to its log."""
    assert host.check_output("redis-cli SAVE") == "OK"


def rotated_files(host):
    return {name for name in host.file(LOG_DIR).listdir()
            if name.startswith("redis.log.")}


def test_rule_file(host):
    rule = host.file(rule_path(host))
    assert rule.exists, f"{rule.path} not found"
    assert rule.user == "root"
    assert rule.mode == 0o644
    assert f"{LOGFILE} {{" in rule.content_string


def test_logrotate_config_has_one_rule_and_no_error_for_redis(host):
    """The full logrotate config covers the log once and reports no error.

    A second rule for the log file, such as the package's own rule, makes
    logrotate report a duplicate log entry and skip it. An unsafe log folder
    makes logrotate report an error and skip the file.
    """
    result = host.run("logrotate --debug /etc/logrotate.conf")
    lines = (result.stdout + result.stderr).splitlines()
    errors = [line for line in lines
              if line.startswith("error:") and "redis" in line]
    assert not errors
    assert lines.count(f"considering log {LOGFILE}") == 1


def test_forced_rotation_moves_the_log_and_redis_starts_a_new_one(host):
    """After a rotation, Redis writes to a new file, without a restart."""
    state_file = "/tmp/redis-logrotate-test-rotation.state"
    write_log_line(host)
    mode = host.file(LOGFILE).mode
    pid = main_pid(host)

    force_rotation(host, state_file)
    rotated = host.file(f"{LOGFILE}.1")
    assert rotated.exists, "the log file wasn't renamed"
    rotated_size = rotated.size

    write_log_line(host)
    log = host.file(LOGFILE)
    assert log.exists, "Redis didn't create a new log file"
    assert log.user == REDIS_USER
    assert log.mode == mode
    assert "DB saved on disk" in log.content_string
    assert host.file(f"{LOGFILE}.1").size == rotated_size, \
        "Redis kept writing to the rotated file"
    assert main_pid(host) == pid, "Redis restarted"


def test_rotation_keeps_only_the_configured_number_of_files(host):
    """Rotating past the limit deletes the oldest file."""
    state_file = "/tmp/redis-logrotate-test-retention.state"
    marker = "redis-logrotate-test-oldest-file"
    write_log_line(host)
    host.check_output(f"echo {marker} >> {LOGFILE}")

    for _ in range(ROTATE + 1):
        force_rotation(host, state_file)
        write_log_line(host)

    # delaycompress leaves the newest rotated file uncompressed.
    expected = {f"redis.log.{i}.gz" for i in range(2, ROTATE + 1)}
    expected.add("redis.log.1")
    assert rotated_files(host) == expected
    assert host.run(f"zgrep --quiet {marker} {LOGFILE}*").rc == 1, \
        "the oldest rotated file is still there"
