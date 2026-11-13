"""Read one file per request on a persistent authenticated SSH exec channel."""
import argparse
from pathlib import Path
import sys


def serve(source, incoming, outgoing):
    counter = 0
    for line in incoming:
        request, nonce = line.decode('ascii').split()
        request = int(request)
        counter += 1  # process state must survive CRIU, rather than restarting after cut
        body = Path(source).read_bytes()  # reopen for each request; no persistent file cache
        outgoing.write(f'{request} {nonce} {counter} {len(body)}\n'.encode('ascii'))
        outgoing.write(body)
        outgoing.flush()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--file', required=True)
    args = parser.parse_args()
    serve(args.file, sys.stdin.buffer, sys.stdout.buffer)
