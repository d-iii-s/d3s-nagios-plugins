#!/usr/bin/env python3

#
# Copyright 2026 Vojtech Horky
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
#

import re
from d3s.nagios import NagiosPluginBase


# How to read the installed packages from each package manager: the command
# (called only once) and a regular expression that parses its output lines
# into the package name and version.
# To support another package manager, add it here and to OS_PACKAGE_MANAGERS
# and add its package name regexes to PACKAGES.
PACKAGE_MANAGERS = {
    # DNF systems: the RPM database is much faster to query than DNF itself.
    'dnf': {
        'command': ['rpm', '-qa', '--queryformat', '%{NAME} %{VERSION}-%{RELEASE}\\n'],
        'line_re': re.compile(r'^(?P<name>\S+)\s+(?P<version>\S+)$'),
    },
    # APT systems: only installed packages (status "ii") are listed.
    'apt': {
        'command': ['dpkg-query', '-W', '-f', '${db:Status-Abbrev} ${Package} ${Version}\\n'],
        'line_re': re.compile(r'^ii\s+(?P<name>\S+)\s+(?P<version>\S+)$'),
    },
    # Arch systems.
    'pacman': {
        'command': ['pacman', '-Q'],
        'line_re': re.compile(r'^(?P<name>\S+)\s+(?P<version>\S+)$'),
    },
}

# Maps distribution IDs (ID and ID_LIKE from /etc/os-release) to package managers.
OS_PACKAGE_MANAGERS = {
    'fedora': 'dnf',
    'rhel': 'dnf',
    'centos': 'dnf',
    'debian': 'apt',
    'ubuntu': 'apt',
    'arch': 'pacman',
}

# Packages to report, the key is used as the name of the reported value.
# The value maps the package manager to a regular expression that must match
# the whole package name (several packages may match, e.g., versioned names).
PACKAGES = {
    'glibc': {'dnf': r'glibc', 'apt': r'libc6', 'pacman': r'glibc'},
    'openssl': {'dnf': r'openssl-libs', 'apt': r'libssl[0-9.]+(t64)?', 'pacman': r'openssl'},
    'openssh': {'dnf': r'openssh-server', 'apt': r'openssh-server', 'pacman': r'openssh'},
    'nginx': {'dnf': r'nginx', 'apt': r'nginx', 'pacman': r'nginx(-mainline)?'},
    'apache': {'dnf': r'httpd', 'apt': r'apache2', 'pacman': r'apache'},
    'php': {'dnf': r'php-cli', 'apt': r'php[0-9.]*-cli', 'pacman': r'php'},
    'libvirt': {'dnf': r'libvirt-daemon', 'apt': r'libvirt-daemon', 'pacman': r'libvirt'},
    'systemd': {'dnf': r'systemd', 'apt': r'systemd', 'pacman': r'systemd'},
    'sudo': {'dnf': r'sudo', 'apt': r'sudo', 'pacman': r'sudo'},
    'curl': {'dnf': r'curl', 'apt': r'curl', 'pacman': r'curl'},
    'mariadb': {'dnf': r'mariadb-server', 'apt': r'mariadb-server', 'pacman': r'mariadb'},
    'postgresql': {'dnf': r'postgresql-server', 'apt': r'postgresql-[0-9]+', 'pacman': r'postgresql'},
}

# Packages shown in the status message.
MESSAGE_PACKAGES = ('glibc', 'openssl')


class CheckPackageVersions(NagiosPluginBase):
    """
    Reports kernel, glibc and OpenSSL versions and versions of notable packages.

    Never reports a warning or critical status, except when the information
    cannot be read (e.g., unsupported distribution).

    ===

    Example output:

    PKG-VERSIONS OK - kernel 6.8.0-45-generic, glibc 2.39-0ubuntu8.3, openssl 3.0.13-0ubuntu3.4
    glibc=2.39-0ubuntu8.3
    kernel=6.8.0-45-generic
    nginx=1.24.0-2ubuntu7.1
    openssh=1:9.6p1-3ubuntu13.5
    openssl=3.0.13-0ubuntu3.4
    package_manager=apt
    """

    OS_RELEASE_RE = re.compile('^([a-z_A-Z]+)=["]?([^"]*)["]?$')

    def __init__(self):
        NagiosPluginBase.__init__(self, 'PKG-VERSIONS')

    def determine_package_manager_(self):
        """ Returns the package manager name or None for unsupported OS. """
        os_ids = []
        for entry in self.grep_lines(CheckPackageVersions.OS_RELEASE_RE, self.read_file('/etc/os-release')):
            if entry.group(1) == 'ID':
                os_ids.insert(0, entry.group(2))
            elif entry.group(1) == 'ID_LIKE':
                os_ids.extend(entry.group(2).split())
        for os_id in os_ids:
            if os_id in OS_PACKAGE_MANAGERS:
                return OS_PACKAGE_MANAGERS[os_id]
        return None

    def read_installed_packages_(self, manager):
        """ Returns dictionary of package name to the set of installed versions. """
        info = PACKAGE_MANAGERS[manager]
        packages = {}
        output = self.read_command_output(info['command'])
        for line in self.grep_lines(info['line_re'], output):
            packages.setdefault(line.group('name'), set()).add(line.group('version'))
        return packages

    def collect(self):
        try:
            manager = self.determine_package_manager_()
            if manager is None:
                self.worsen_to_critical()
                self.set_message('unable to determine package manager (unsupported OS)')
                return
            kernel = next(self.read_command_output(['uname', '-r']), '')
            packages = self.read_installed_packages_(manager)
        except IOError as e:
            self.worsen_to_critical()
            self.set_message(f'unable to read version information: {e}')
            return
        if not kernel:
            self.worsen_to_critical()
            self.set_message('unable to determine kernel version')
            return
        if not packages:
            self.worsen_to_critical()
            self.set_message(f'unable to read installed packages using {manager}')
            return

        self.add_extra_data('package_manager', manager)
        self.add_extra_data('kernel', kernel)
        for key, names in PACKAGES.items():
            if manager not in names:
                continue
            name_re = re.compile(names[manager])
            versions = set()
            for name, name_versions in packages.items():
                if name_re.fullmatch(name):
                    versions.update(name_versions)
            if versions:
                self.add_extra_data(key, ', '.join(sorted(versions)))
            elif key in MESSAGE_PACKAGES:
                self.add_extra_data(key, 'n/a')

        self.set_message_from_data('kernel {kernel}, glibc {glibc}, openssl {openssl}')


def main():
    """
    Module main for execution from shell script.
    """
    CheckPackageVersions().run(True)

if __name__ == '__main__':
    main()
