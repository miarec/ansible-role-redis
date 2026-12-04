"""Package install with redis_logrotate_enabled: false.

The role leaves the package's logrotate rule as the package installed it.
"""
import os

import testinfra.utils.ansible_runner

testinfra_hosts = testinfra.utils.ansible_runner.AnsibleRunner(
    os.environ['MOLECULE_INVENTORY_FILE']).get_hosts('package')


def package_rule(host):
    """The package that ships the rule, and the rule's path."""
    if host.system_info.distribution == "ubuntu":
        return "redis-server", "/etc/logrotate.d/redis-server"
    return "redis", "/etc/logrotate.d/redis"


def test_only_the_package_rule_exists(host):
    _, rule = package_rule(host)
    rules = [f"/etc/logrotate.d/{name}"
             for name in host.file("/etc/logrotate.d").listdir()
             if "redis" in name]
    assert rules == [rule]


def test_package_rule_is_unchanged(host):
    """The package manager reports no change to the rule file."""
    package, rule = package_rule(host)
    if host.system_info.distribution == "ubuntu":
        verify = f"dpkg --verify {package}"
    else:
        verify = f"rpm --verify {package}"
    # Both commands list only the files that differ from the package. rpm
    # exits with 1 because the role changed redis.conf.
    changed = host.run(verify).stdout.splitlines()
    assert not [line for line in changed if line.endswith(f" {rule}")]
