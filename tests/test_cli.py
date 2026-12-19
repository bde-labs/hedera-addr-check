import io
import os
import pathlib
import stat
import subprocess
import sys
import unittest
from unittest import mock

from hedera_addr_check import cli

ROOT = pathlib.Path(__file__).resolve().parent.parent
ZERO = ['0.0.1-dfkxr', '0.0.4-cjcuq', '0.0.5-ktach', '0.0.6-tcxjy', '0.0.12-uuuup', '0.0.123-vfmkw', '0.0.1234567890-zbhlt', '12.345.6789-aoyyt', '1.23.456-adpbr']
OTHER = ['0.0.1-xzlgq', '0.0.4-xdddp', '0.0.5-fnalg', '0.0.6-nwxsx', '0.0.12-povdo', '0.0.123-pzmtv', '0.0.1234567890-tvhus', '12.345.6789-vizhs', '1.23.456-uxpkq']
LEDGER = '0x000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f'
LONG = LEDGER + ' 9999999999999999999.8888888888888888888.7777777777777777777-klfqi'


class CLITests(unittest.TestCase):
    def assert_record(self, record, expected, status=None):
        if isinstance(record, str):
            record = record.encode('utf-8')
        if status is None:
            status = 1 if expected.startswith('error ') else 0
        self.assertEqual(cli.judge(record), (status, expected + '\n'))

    def run_main(self, args):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(sys, 'argv', ['hedera-addr-check'] + args), mock.patch.object(sys, 'stdout', out), mock.patch.object(sys, 'stderr', err):
            code = cli.main()
        return code, out.getvalue(), err.getvalue()

    def run_module(self, module, *args):
        return subprocess.run([sys.executable, '-B', '-m', module, *args], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)

    def test_ledger_00_nine_with_checksum(self):
        for address in ZERO:
            self.assert_record('0x00 ' + address, 'hedera 0x00 ' + address)

    def test_ledger_00_nine_without_checksum(self):
        for address in ZERO:
            self.assert_record('0x00 ' + address.split('-')[0], 'hedera 0x00 ' + address)

    def test_ledger_a1ff01_nine_with_checksum(self):
        for address in OTHER:
            self.assert_record('0xa1ff01 ' + address, 'hedera 0xa1ff01 ' + address)
            self.assert_record('0xa1ff01 ' + address.split('-')[0], 'hedera 0xa1ff01 ' + address)

    def test_a1ff01_letters_fail_on_00(self):
        for address in OTHER:
            self.assert_record('0x00 ' + address, 'error bad-checksum')

    def test_shape_rejects_bad_address(self):
        for address in ('0.00.123', '0.0.0123-vfmkw', '0.0.123vfmkw', '0.123', '0.0.123.', '0.0.123-vf', '0.0.123-vfm-kw', '0.0.123-vfmkwxxxx'):
            self.assert_record('0x00 ' + address, 'error bad-address')

    def test_upper_and_hash_bad_char(self):
        for record in ('0x00 0.0.123-VFMKW', '0x00 0.0.123-vFmKw', '0x00 0.0.123' + chr(35) + 'vfmkw', '0xA1FF01 0.0.1-xzlgq'):
            self.assert_record(record, 'error bad-char')

    def test_collision_gyebe(self):
        for address in ('0.0.39004-gyebe', '0.0.10690-gyebe'):
            self.assert_record('0x00 ' + address, 'hedera 0x00 ' + address)

    def test_thirty_two_byte_ledger_klfqi(self):
        self.assertEqual(len(LONG), 132)
        self.assert_record(LONG, 'hedera ' + LONG)

    def test_max_line_with_lf(self):
        self.assert_record(LONG + '\n', 'hedera ' + LONG)

    def test_abcde_bad_checksum(self):
        self.assert_record('0x00 0.0.123-abcde', 'error bad-checksum')

    def test_124_vfmkw_bad_checksum(self):
        self.assert_record('0x00 0.0.124-vfmkw', 'error bad-checksum')

    def test_124_canonical_dpjsn(self):
        self.assert_record('0x00 0.0.124', 'hedera 0x00 0.0.124-dpjsn')

    def test_spaces_around_dash_bad_line(self):
        self.assert_record('0x00 0.0.123 - vfmkw', 'error bad-line')

    def test_odd_hex_bad_ledger(self):
        self.assert_record('0xa1ff0 0.0.0', 'error bad-ledger')

    def test_bare_0x_bad_ledger(self):
        self.assert_record('0x 0.0.0', 'error bad-ledger')

    def test_missing_0x_bad_ledger(self):
        self.assert_record('00 0.0.0', 'error bad-ledger')

    def test_x_in_hex_bad_ledger(self):
        self.assert_record('0x0x00 0.0.0', 'error bad-ledger')

    def test_twenty_digits_bad_address(self):
        self.assert_record('0x00 ' + '1' * 20 + '.0.1', 'error bad-address')

    def test_nineteen_digits_aosfy(self):
        self.assert_record('0x00 1111111111111111111.0.1', 'hedera 0x00 1111111111111111111.0.1-aosfy')

    def test_thirty_three_byte_ledger_bad_ledger(self):
        self.assert_record('0x' + 'ab' * 33 + ' 0.0.0', 'error bad-ledger')

    def test_zero_account_uvnqa(self):
        self.assert_record('0x00 0.0.0', 'hedera 0x00 0.0.0-uvnqa')

    def test_wide_zero_ledger_same_letters(self):
        self.assert_record('0x0000 0.0.123', 'hedera 0x0000 0.0.123-vfmkw')

    def test_ledger_01_esxsf(self):
        self.assert_record('0x01 0.0.123', 'hedera 0x01 0.0.123-esxsf')

    def test_leading_zero_byte_same_letters(self):
        self.assert_record('0x00a1ff01 0.0.123', 'hedera 0x00a1ff01 0.0.123-pzmtv')

    def test_trailing_zero_byte_pbxcr(self):
        self.assert_record('0xa1ff0100 0.0.123', 'hedera 0xa1ff0100 0.0.123-pbxcr')

    def test_swapped_digit_bad_checksum(self):
        self.assert_record('0x00 0.0.132-vfmkw', 'error bad-checksum')

    def test_checksum_digit_bad_address(self):
        self.assert_record('0x00 0.0.123-vfm1w', 'error bad-address')

    def test_near_typo_csury(self):
        self.assert_record('0x00 0.0.3904', 'hedera 0x00 0.0.3904-csury')

    def test_134_too_large(self):
        self.assert_record(b'A' * 134, 'error too-large')

    def test_133_upper_bad_char(self):
        self.assert_record(b'A' * 133, 'error bad-char')

    def test_second_lf_bad_char(self):
        self.assert_record(b'0x00 0.0.0\n\n', 'error bad-char')

    def test_cr_bad_char(self):
        self.assert_record(b'0x00 0.0.0\r', 'error bad-char')

    def test_crlf_bad_char(self):
        self.assert_record(b'0x00 0.0.0\r\n', 'error bad-char')

    def test_tab_bad_char(self):
        self.assert_record(b'0x00\t0.0.0', 'error bad-char')

    def test_vt_bad_char(self):
        self.assert_record(b'0x00\x0b0.0.0', 'error bad-char')

    def test_nbsp_bad_char(self):
        self.assert_record('0x00' + chr(160) + '0.0.0', 'error bad-char')

    def test_nul_bad_char(self):
        self.assert_record(b'0x00 0.0.0\x00', 'error bad-char')

    def test_arabic_digit_bad_char(self):
        self.assert_record('0x00 0.0.' + chr(0x661), 'error bad-char')

    def test_fullwidth_digit_bad_char(self):
        self.assert_record('0x00 0.0.' + chr(0xff11), 'error bad-char')

    def test_empty_bad_line(self):
        self.assert_record(b'', 'error bad-line')

    def test_lone_lf_bad_line(self):
        self.assert_record(b'\n', 'error bad-line')

    def test_missing_space_bad_line(self):
        self.assert_record('0x000.0.123-vfmkw', 'error bad-line')

    def test_two_spaces_bad_line(self):
        self.assert_record('  ', 'error bad-line')

    def test_leading_space_bad_line(self):
        self.assert_record(' 0x00 0.0.123-vfmkw', 'error bad-line')

    def test_trailing_space_bad_line(self):
        self.assert_record('0x00 0.0.123-vfmkw ', 'error bad-line')

    def test_no_args_usage(self):
        self.assertEqual(self.run_main([]), (2, '', 'usage: hedera-addr-check <file>\n'))

    def test_two_paths_usage(self):
        with mock.patch.object(cli.os, 'lstat') as lookup:
            self.assertEqual(self.run_main(['one', 'two']), (2, '', 'usage: hedera-addr-check <file>\n'))
            lookup.assert_not_called()

    def test_unknown_flag_usage(self):
        self.assertEqual(self.run_main(['--unknown']), (2, '', 'usage: hedera-addr-check <file>\n'))

    def test_double_dash_usage(self):
        self.assertEqual(self.run_main(['--']), (2, '', 'usage: hedera-addr-check <file>\n'))

    def test_short_unknown_usage(self):
        self.assertEqual(self.run_main(['-z']), (2, '', 'usage: hedera-addr-check <file>\n'))

    def test_newline_in_flag_usage(self):
        self.assertEqual(self.run_main(['--bad\ninjected']), (2, '', 'usage: hedera-addr-check <file>\n'))

    def test_help_short(self):
        self.assertEqual(self.run_main(['-h']), (0, 'hedera-addr-check <file>\nCheck one saved Hedera address and ledger id.\n', ''))

    def test_help_long(self):
        self.assertEqual(self.run_main(['--help']), (0, 'hedera-addr-check <file>\nCheck one saved Hedera address and ledger id.\n', ''))

    def test_help_with_path_is_usage(self):
        self.assertEqual(self.run_main(['--help', 'file']), (2, '', 'usage: hedera-addr-check <file>\n'))

    def test_dash_is_missing_file(self):
        with mock.patch.object(cli.os, 'lstat', side_effect=FileNotFoundError), mock.patch.object(sys, 'stdin', io.StringIO('0x00 0.0.0')):
            self.assertEqual(self.run_main(['-']), (1, 'error unreadable\n', ''))

    def test_module_main_usage(self):
        result = self.run_module('hedera_addr_check')
        self.assertEqual((result.returncode, result.stdout, result.stderr), (2, b'', b'usage: hedera-addr-check <file>\n'))

    def test_module_cli_usage(self):
        result = self.run_module('hedera_addr_check.cli')
        self.assertEqual((result.returncode, result.stdout, result.stderr), (2, b'', b'usage: hedera-addr-check <file>\n'))

    def test_clean_sample(self):
        result = self.run_module('hedera_addr_check', 'samples/clean.txt')
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, b'hedera 0x00 0.0.123-vfmkw\n', b''))
        self.assertEqual((ROOT / 'samples/clean.txt').read_bytes(), b'0x00 0.0.123-vfmkw\n')

    def test_failing_sample(self):
        result = self.run_module('hedera_addr_check', 'samples/failing.txt')
        self.assertEqual((result.returncode, result.stdout, result.stderr), (1, b'error bad-checksum\n', b''))
        self.assertEqual((ROOT / 'samples/failing.txt').read_bytes(), b'0x00 0.0.123-abcde\n')

    def test_missing_path_unreadable(self):
        with mock.patch.object(cli.os, 'lstat', side_effect=FileNotFoundError):
            self.assertEqual(self.run_main(['missing']), (1, 'error unreadable\n', ''))

    def test_directory_unreadable(self):
        with mock.patch.object(cli.os, 'open') as opened:
            self.assertEqual(self.run_main([str(ROOT / 'samples')]), (1, 'error unreadable\n', ''))
            opened.assert_not_called()

    def test_dot_git_unreadable(self):
        with mock.patch.object(cli.os, 'lstat', side_effect=FileNotFoundError):
            self.assertEqual(self.run_main(['.git']), (1, 'error unreadable\n', ''))

    def test_symlink_does_not_open(self):
        with mock.patch.object(cli.os, 'lstat', return_value=mock.Mock(st_mode=stat.S_IFLNK)), mock.patch.object(cli.os, 'open') as opened:
            self.assertEqual(self.run_main(['link']), (1, 'error symlink\n', ''))
            opened.assert_not_called()

    def test_open_oserror_unreadable(self):
        with mock.patch.object(cli.os, 'lstat', return_value=mock.Mock(st_mode=stat.S_IFREG)), mock.patch.object(cli.os, 'open', side_effect=OSError):
            self.assertEqual(self.run_main(['file']), (1, 'error unreadable\n', ''))

    def test_read_oserror_unreadable(self):
        with mock.patch.object(cli.os, 'lstat', return_value=mock.Mock(st_mode=stat.S_IFREG)), mock.patch.object(cli.os, 'open', return_value=42), mock.patch.object(cli.os, 'read', side_effect=IsADirectoryError), mock.patch.object(cli.os, 'close') as closed:
            self.assertEqual(self.run_main(['file']), (1, 'error unreadable\n', ''))
            closed.assert_called_once_with(42)

    def test_packaging_metadata(self):
        data = (ROOT / 'pyproject.toml').read_text()
        for item in ('requires = ["setuptools>=77"]', 'build-backend = "setuptools.build_meta"', 'name = "hedera-addr-check"', 'version = "0.1.0"', 'description = "Check one saved Hedera address and ledger id offline."', 'requires-python = ">=3.9"', 'license = "MIT"', '"hedera", "address", "checksum", "ledger", "validator", "offline"', 'hedera-addr-check = "hedera_addr_check.cli:main"', 'https://github.com/bde-labs/hedera-addr-check"', 'https://github.com/bde-labs/hedera-addr-check/issues"', 'packages = ["hedera_addr_check"]'):
            self.assertIn(item, data)

    def test_check_script_offline(self):
        path = ROOT / 'check'
        self.assertTrue(path.stat().st_mode & 0o111)
        data = path.read_text()
        self.assertIn('python3 -B', data)
        self.assertNotIn('mktemp', data)
