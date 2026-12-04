"""Source install with redis_logrotate_enabled: false.

No package ships a rule for a source install, and the role installs none.
"""
import os

import testinfra.utils.ansible_runner

testinfra_hosts = testinfra.utils.ansible_runner.AnsibleRunner(
    os.environ['MOLECULE_INVENTORY_FILE']).get_hosts('source')


def test_no_redis_rule(host):
    rules_dir = host.file("/etc/logrotate.d")
    rules = rules_dir.listdir() if rules_dir.exists else []
    assert not [name for name in rules if "redis" in name]


def test_redis_is_running(host):
    """The role ran through on this host, so the check above means something."""
    assert host.service("redis_6379").is_running
