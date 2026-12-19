import os
import stat
import sys


def checksum(address: str, ledger: str) -> str:
    p3, p5 = 26 ** 3, 26 ** 5
    sd0 = sd1 = sd = sh = 0
    for index, char in enumerate(address):
        value = 10 if char == '.' else ord(char) - ord('0')
        if index % 2:
            sd1 = (sd1 + value) % 11
        else:
            sd0 = (sd0 + value) % 11
        sd = (sd * 31 + value) % p3
    for index in range(2, len(ledger), 2):
        value = 0
        for char in ledger[index:index + 2]:
            value = value * 16 + (ord(char) - ord('0') if char <= '9' else ord(char) - ord('a') + 10)
        sh = (sh * 31 + value) % p5
    for _ in range(6):
        sh = sh * 31 % p5
    c = ((((len(address) % 5) * 11 + sd0) * 11 + sd1) * p3 + sd + sh) % p5
    cp = c * 1000003 % p5
    letters = ''
    for _ in range(5):
        letters = chr(ord('a') + cp % 26) + letters
        cp //= 26
    return letters


def judge(data: bytes) -> tuple:
    if len(data) >= 134:
        return 1, 'error too-large\n'
    if data.endswith(b'\n'):
        data = data[:-1]
    if any(not (48 <= byte <= 57 or 97 <= byte <= 122 or byte in (32, 45, 46)) for byte in data):
        return 1, 'error bad-char\n'
    if data.count(b' ') != 1:
        return 1, 'error bad-line\n'
    ledger_bytes, address_bytes = data.split(b' ')
    if not ledger_bytes or not address_bytes:
        return 1, 'error bad-line\n'
    ledger, address = ledger_bytes.decode('ascii'), address_bytes.decode('ascii')
    digits = ledger[2:]
    if not ledger.startswith('0x') or not 2 <= len(digits) <= 64 or len(digits) % 2 or any(c not in '0123456789abcdef' for c in digits):
        return 1, 'error bad-ledger\n'
    parts = address.split('-')
    if len(parts) > 2 or (len(parts) == 2 and (len(parts[1]) != 5 or any(c < 'a' or c > 'z' for c in parts[1]))):
        return 1, 'error bad-address\n'
    numbers = parts[0].split('.')
    if len(numbers) != 3 or any(not n or len(n) > 19 or (len(n) > 1 and n[0] == '0') or any(c < '0' or c > '9' for c in n) for n in numbers):
        return 1, 'error bad-address\n'
    suffix = checksum(parts[0], ledger)
    if len(parts) == 2 and parts[1] != suffix:
        return 1, 'error bad-checksum\n'
    return 0, 'hedera ' + ledger + ' ' + parts[0] + '-' + suffix + '\n'


def main() -> int:
    args = sys.argv[1:]
    if len(args) != 1:
        sys.stderr.write('usage: hedera-addr-check <file>\n')
        return 2
    path = args[0]
    if path in ('-h', '--help'):
        sys.stdout.write('hedera-addr-check <file>\nCheck one saved Hedera address and ledger id.\n')
        return 0
    if path.startswith('-') and path != '-':
        sys.stderr.write('usage: hedera-addr-check <file>\n')
        return 2
    try:
        mode = os.lstat(path).st_mode
        if stat.S_ISLNK(mode):
            code, output = 1, 'error symlink\n'
        elif not stat.S_ISREG(mode):
            code, output = 1, 'error unreadable\n'
        else:
            fd = os.open(path, os.O_RDONLY)
            try:
                data = os.read(fd, 134)
            finally:
                os.close(fd)
            code, output = judge(data)
    except OSError:
        code, output = 1, 'error unreadable\n'
    sys.stdout.write(output)
    return code


if __name__ == '__main__':
    sys.exit(main())
