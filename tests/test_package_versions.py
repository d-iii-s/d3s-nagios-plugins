import pytest

from d3s.nagios_plugins.check_package_versions import CheckPackageVersions

RPM_CMD = "rpm -qa --queryformat %{NAME} %{VERSION}-%{RELEASE}\\n"
DPKG_CMD = "dpkg-query -W -f ${db:Status-Abbrev} ${Package} ${Version}\\n"


def patch_os_release(mp, os_release):
    mp.patch_file('/etc/os-release', os_release)


def patch_fedora(mp, os_release='ID=fedora\nVERSION_ID=43\n'):
    patch_os_release(mp, os_release)
    mp.patch_process('uname -r', '7.0.0-test.fc43.x86_64')
    mp.patch_process(RPM_CMD, """
glibc 2.42-4.fc43
glibc 2.42-4.fc43
openssl-libs 3.5.4-1.fc43
openssl 3.5.4-1.fc43
openssh-server 10.0p1-5.fc43
httpd 2.4.65-1.fc43
php-cli 8.4.14-1.fc43
php-fpm 8.4.14-1.fc43
bash 5.3.0-2.fc43
gpg-pubkey 105ef944-65ca83d1
""")


def patch_arch(mp, os_release='ID=arch\n'):
    patch_os_release(mp, os_release)
    mp.patch_process('uname -r', '6.12.1-arch1-1')
    mp.patch_process('pacman -Q', """
bash 5.2.037-2
glibc 2.40+r16+gaa533d58ff-2
openssl 3.4.0-1
openssh 9.9p1-1
nginx-mainline 1:1.27.3-1
php 8.3.14-1
linux 6.12.1.arch1-1
""")


def patch_debian(mp, os_release='ID=debian\nVERSION_ID="12"\n'):
    patch_os_release(mp, os_release)
    mp.patch_process('uname -r', '6.1.0-37-amd64')
    mp.patch_process(DPKG_CMD, """
ii  libc6 2.36-9+deb12u10
ii  libc6 2.36-9+deb12u10
ii  libssl3 3.0.17-1~deb12u2
ii  openssh-server 1:9.2p1-2+deb12u7
ii  nginx 1.22.1-9+deb12u2
rc  apache2 2.4.62-1~deb12u2
ii  php8.2-cli 8.2.29-1~deb12u1
ii  php8.2-fpm 8.2.29-1~deb12u1
ii  libapache2-mod-php8.2 8.2.29-1~deb12u1
ii  postgresql-15 15.14-0+deb12u1
ii  postgresql-client-15 15.14-0+deb12u1
ii  bash 5.2.15-2+b8
ii  php 2:8.4+101+0~20261021.78+ubuntu22.04~1.gbp53f25f
ii  wget 1.21.2-2ubuntu1.6
""")


@pytest.fixture
def mp(mock_plugin):
    return mock_plugin


def test_fedora(mp):
    patch_fedora(mp)
    mp.run(CheckPackageVersions())
    assert mp.get_stdout().split('\n') == [
        "PKG-VERSIONS OK - kernel 7.0.0-test.fc43.x86_64, glibc 2.42-4.fc43, openssl 3.5.4-1.fc43",
        "apache=2.4.65-1.fc43",
        "glibc=2.42-4.fc43",
        "kernel=7.0.0-test.fc43.x86_64",
        "openssh=10.0p1-5.fc43",
        "openssl=3.5.4-1.fc43",
        "package_manager=dnf",
        "php=8.4.14-1.fc43",
    ]


def test_debian(mp):
    patch_debian(mp)
    mp.run(CheckPackageVersions())
    assert mp.get_stdout().split('\n') == [
        "PKG-VERSIONS OK - kernel 6.1.0-37-amd64, glibc 2.36-9+deb12u10, openssl 3.0.17-1~deb12u2",
        "glibc=2.36-9+deb12u10",
        "kernel=6.1.0-37-amd64",
        "nginx=1.22.1-9+deb12u2",
        "openssh=1:9.2p1-2+deb12u7",
        "openssl=3.0.17-1~deb12u2",
        "package_manager=apt",
        "php=8.2.29-1~deb12u1",
        "postgresql=15.14-0+deb12u1",
    ]


def test_derivative_is_recognized_by_id_like(mp):
    patch_fedora(mp, 'ID="rocky"\nID_LIKE="rhel centos fedora"\n')
    mp.run(CheckPackageVersions())
    assert "package_manager=dnf" in mp.get_stdout().split('\n')

    patch_debian(mp, 'ID=ubuntu\nID_LIKE=debian\n')
    mp.run(CheckPackageVersions())
    assert "package_manager=apt" in mp.get_stdout().split('\n')


def test_different_versions_are_all_reported(mp):
    patch_fedora(mp)
    mp.patch_process(RPM_CMD, "glibc 2.42-4.fc43\nglibc 2.42-5.fc43\nopenssl-libs 3.5.4-1.fc43\n")
    mp.run(CheckPackageVersions())
    assert mp.get_stdout().split('\n')[0] == \
        "PKG-VERSIONS OK - kernel 7.0.0-test.fc43.x86_64, glibc 2.42-4.fc43, 2.42-5.fc43, openssl 3.5.4-1.fc43"


def test_missing_message_packages_are_not_an_error(mp):
    patch_fedora(mp)
    mp.patch_process(RPM_CMD, "bash 5.3.0-2.fc43\n")
    mp.run(CheckPackageVersions())
    assert mp.get_stdout().split('\n')[0] == \
        "PKG-VERSIONS OK - kernel 7.0.0-test.fc43.x86_64, glibc n/a, openssl n/a"


def test_unsupported_os(mp):
    patch_os_release(mp, 'ID=plan9\n')
    mp.run(CheckPackageVersions())
    assert mp.get_stdout() == "PKG-VERSIONS CRITICAL - unable to determine package manager (unsupported OS)"


def test_unreadable_package_list(mp):
    patch_fedora(mp)
    mp.patch_process(RPM_CMD, "error: cannot open Packages database in /var/lib/rpm")
    mp.run(CheckPackageVersions())
    assert mp.get_stdout() == "PKG-VERSIONS CRITICAL - unable to read installed packages using dnf"


def test_package_manager_is_queried_once(mp):
    patch_debian(mp)
    calls = []
    original = mp.mock_read_command_output
    mp.mock_read_command_output = lambda cmd: calls.append(cmd) or original(cmd)
    mp.run(CheckPackageVersions())
    assert len(calls) == 2  # uname and the package manager


def test_package_manager_not_available(mp):
    patch_fedora(mp)
    original = mp.mock_read_command_output

    def failing(cmd):
        if cmd[0] == 'rpm':
            raise FileNotFoundError(2, 'No such file or directory')
        return original(cmd)

    mp.mock_read_command_output = failing
    mp.run(CheckPackageVersions())
    assert mp.get_stdout() == \
        "PKG-VERSIONS CRITICAL - unable to read version information: [Errno 2] No such file or directory"


def test_kernel_version_not_available(mp):
    patch_fedora(mp)
    mp.patch_process('uname -r', '')
    mp.run(CheckPackageVersions())
    assert mp.get_stdout() == "PKG-VERSIONS CRITICAL - unable to determine kernel version"


def test_real_ubuntu_output(mp):
    # Real dpkg-query output (the tool's error lines for missing packages included).
    patch_os_release(mp, 'ID=ubuntu\nID_LIKE=debian\nVERSION_ID="22.04"\n')
    mp.patch_process('uname -r', '5.15.0-160-generic')
    mp.patch_process(DPKG_CMD, """
ii  apache2 2.4.52-1ubuntu4.29
ii  libc6 2.35-0ubuntu3.19
un  libssl1.1 
ii  libssl3 3.0.2-0ubuntu1.31
ii  openssh-server 1:8.9p1-3ubuntu0.18
un  php-cli 
rc  php7.4-cli 7.4.3-4ubuntu2.29
ii  php8.1-cli 8.1.34-9+0~20261021.82+ubuntu22.04~1.gbp4e430a
ii  php8.4-cli 8.4.27-1+0~20261021.57+ubuntu22.04~1.gbp7636b9
dpkg-query: no packages found matching nginx
dpkg-query: no packages found matching libvirt-daemon
""")
    mp.run(CheckPackageVersions())
    assert mp.get_stdout().split('\n') == [
        "PKG-VERSIONS OK - kernel 5.15.0-160-generic, glibc 2.35-0ubuntu3.19, openssl 3.0.2-0ubuntu1.31",
        "apache=2.4.52-1ubuntu4.29",
        "glibc=2.35-0ubuntu3.19",
        "kernel=5.15.0-160-generic",
        "openssh=1:8.9p1-3ubuntu0.18",
        "openssl=3.0.2-0ubuntu1.31",
        "package_manager=apt",
        "php=8.1.34-9+0~20261021.82+ubuntu22.04~1.gbp4e430a, 8.4.27-1+0~20261021.57+ubuntu22.04~1.gbp7636b9",
    ]


def test_arch(mp):
    patch_arch(mp)
    mp.run(CheckPackageVersions())
    assert mp.get_stdout().split('\n') == [
        "PKG-VERSIONS OK - kernel 6.12.1-arch1-1, glibc 2.40+r16+gaa533d58ff-2, openssl 3.4.0-1",
        "glibc=2.40+r16+gaa533d58ff-2",
        "kernel=6.12.1-arch1-1",
        "nginx=1:1.27.3-1",
        "openssh=9.9p1-1",
        "openssl=3.4.0-1",
        "package_manager=pacman",
        "php=8.3.14-1",
    ]


def test_arch_derivative_is_recognized_by_id_like(mp):
    patch_arch(mp, 'ID=endeavouros\nID_LIKE=arch\n')
    mp.run(CheckPackageVersions())
    assert "package_manager=pacman" in mp.get_stdout().split('\n')
