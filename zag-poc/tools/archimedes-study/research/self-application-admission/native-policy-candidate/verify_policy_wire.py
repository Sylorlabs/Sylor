"""Independent exact wire validator for the proposed policy-evidence inner v2.
Research test aid only. It binds supplied bytes to externally supplied expected
fields and pins, not actual process execution, identity, or authorization.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

MAX_WIRE = 1_048_576
MAX_FIELDS = 8192
MAX_ARTIFACT = 67_108_864
HEX = re.compile(rb"[0-9a-f]*")

def sha(data):
    return hashlib.sha256(data).hexdigest().encode("ascii")

def encode(fields):
    if not 1 <= len(fields) <= MAX_FIELDS:
        raise ValueError("field count")
    payload = b"ZAGEV1\n" + b"".join(x.hex().encode("ascii") + b"\n" for x in fields)
    wire = payload + b"!" + sha(payload) + b"\n"
    if len(wire) > MAX_WIRE:
        raise ValueError("wire size")
    return wire

def decode(wire, independent_pin):
    if not 74 <= len(wire) <= MAX_WIRE or sha(wire) != independent_pin:
        raise ValueError("wire size or pin")
    if not wire.startswith(b"ZAGEV1\n") or wire[-66:-65] != b"!" or not wire.endswith(b"\n"):
        raise ValueError("framing")
    payload, seal = wire[:-66], wire[-65:-1]
    if sha(payload) != seal:
        raise ValueError("seal")
    lines = payload[7:].split(b"\n")
    if lines[-1] != b"" or not 1 <= len(lines) - 1 <= MAX_FIELDS:
        raise ValueError("field count/framing")
    fields = []
    for line in lines[:-1]:
        if len(line) % 2 or HEX.fullmatch(line) is None:
            raise ValueError("noncanonical hex")
        fields.append(bytes.fromhex(line.decode("ascii")))
    return fields

def exact_expected(target, closure, config_path, mode_selection, math_selection, argv):
    """For the narrow no-extra-policy-axis, independently absent config fixture."""
    if target not in (b"macos-arm64", b"linux-arm64", b"linux-x86_64"):
        raise ValueError("target")
    if mode_selection not in (0, 1, 2, 3) or math_selection not in (0, 1, 2):
        raise ValueError("selector")
    if not (mode_selection or math_selection) or (mode_selection == 1 and math_selection == 2):
        raise ValueError("v2 requires supported explicit policy")
    if target != b"macos-arm64" and mode_selection:
        raise ValueError("non-macOS explicit mode")
    level = 2 if mode_selection == 0 else mode_selection - 1
    math = int(math_selection == 2 and level > 0)
    decimal = lambda n: str(n).encode("ascii")
    return [
        b"zag-native-build-inputs-v2", target, closure, config_path, b"not-read", b"",
        b"archimedes-policy-v1", decimal(mode_selection), decimal(level),
        b"macos-arm64" if target == b"macos-arm64" else b"no-explicit-mode",
        decimal(math_selection), decimal(math),
        decimal(int(level > 0)), decimal(int(level > 0)), decimal(int(level > 0)),
        decimal(int(level > 0)), b"1", b"4096", *argv
    ]

def verify(compiler, artifact, stored, inputs, provenance, receipt, pins, expected_fields, config_absent_verified):
    """Pins and expected_fields must be supplied by independent collector/plan.
    The no-config fixture requires independent pre/post absence proof; a
    'not-read' input field cannot establish it. This does NOT attest launch.
    """
    try:
        if not config_absent_verified or len(expected_fields) < 19:
            return False
        if expected_fields[:1] != [b"zag-native-build-inputs-v2"] or expected_fields[4:6] != [b"not-read", b""]:
            return False
        if not 0 < len(artifact) <= MAX_ARTIFACT or not 0 < len(compiler) <= MAX_ARTIFACT or stored != artifact:
            return False
        ch, ah, ih, ph = map(sha, (compiler, artifact, inputs, provenance))
        if ch != pins["compiler"] or ah != pins["artifact"] or ph != pins["provenance"]:
            return False
        r = decode(receipt, pins["receipt"])
        fields = decode(inputs, ih)
        if fields != expected_fields:
            return False
        target = expected_fields[1]
        cab = sha(encode([b"zag-content-address-v1", ih, ch, target, ah]))
        expected_outer = [b"zag-content-build-v2", ih, ch, target,
                          ah, str(len(artifact)).encode("ascii"), ph, ch, cab]
        if r != expected_outer:
            return False
        p = decode(provenance, pins["provenance"])
        link = sha(encode([b"zag-custody-link-v1", ah, ah, b"znc", b"content-store", b"native-build", b"0"]))
        return p == [b"zag-artifact-provenance-v1", ah, b"znc", ch, b"synthetic", b"1",
                     b"compiler-input-snapshot", ih, ih, b"synthetic", b"1", b"znc",
                     b"content-store", b"native-build", ah, link]
    except (ValueError, KeyError, TypeError):
        return False

def synthetic_record(fields):
    """Only for unit tests. This is not a real compiler's output."""
    compiler, artifact = b"synthetic-compiler-bytes", b"synthetic-artifact"
    inputs = encode(fields)
    ch, ah, ih = map(sha, (compiler, artifact, inputs))
    link = sha(encode([b"zag-custody-link-v1", ah, ah, b"znc", b"content-store", b"native-build", b"0"]))
    provenance = encode([b"zag-artifact-provenance-v1", ah, b"znc", ch, b"synthetic", b"1",
                         b"compiler-input-snapshot", ih, ih, b"synthetic", b"1", b"znc",
                         b"content-store", b"native-build", ah, link])
    ph = sha(provenance)
    cab = sha(encode([b"zag-content-address-v1", ih, ch, fields[1], ah]))
    receipt = encode([b"zag-content-build-v2", ih, ch, fields[1], ah,
                      str(len(artifact)).encode("ascii"), ph, ch, cab])
    return [compiler, artifact, artifact, inputs, provenance, receipt,
            dict(compiler=ch, artifact=ah, provenance=ph, receipt=sha(receipt))]

def self_test():
    n = 0
    def checked(value, name):
        nonlocal n
        if not value:
            raise AssertionError(name)
        n += 1
    def mutate(record, index, value):
        copy = list(record)
        copy[index] = value
        return copy
    args = [b"/synthetic/main.syl", b"-o", b"/synthetic/program", b"--target", b"macos-arm64",
            b"--archimedes=performance", b"--archimedes-math=off",
            b"--no-zagd", b"--no-foreground-cache", b"--no-zagd-profile"]
    expected = exact_expected(b"macos-arm64", b"synthetic-closure", b"/synthetic/.zagd.conf", 2, 1, args)
    record = synthetic_record(expected)
    checked(verify(*record, expected, True), "coherent exact record")
    checked(sha(b"abc") == b"ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad", "standard sha control")
    checked(decode(encode([b"abc", b"", b"\x00"]), sha(encode([b"abc", b"", b"\x00"]))) == [b"abc", b"", b"\x00"], "canonical empty and binary")
    checked(not verify(*record, expected, False), "no independent config absence")
    for idx, wrong in [(0,b"zag-native-build-inputs-v1"), (1,b"linux-x86_64"), (2,b"changed closure"),
                       (4,b"present"), (7,b"3"), (8,b"2"), (9,b"no-explicit-mode"),
                       (10,b"2"),(11,b"1"),(12,b"0"),(16,b"0"),(17,b"16384"),(len(expected)-1,b"--no-analyze")]:
        modified = expected[:]
        modified[idx] = wrong
        claimed = synthetic_record(modified) # regenerate all internally consistent bytes
        checked(not verify(*claimed, expected, True), f"external fields reject coherent substitution {idx}")
    for index, name in [(0,"compiler"), (1,"artifact"), (2,"store"), (3,"inner"), (4,"provenance"), (5,"outer")]:
        checked(not verify(*mutate(record,index,record[index]+b"x"), expected, True), name)
    badpins = dict(record[6], receipt=b"0"*64)
    checked(not verify(*mutate(record,6,badpins), expected, True), "receipt external pin")
    malformed = b"ZAGEV1\nAA\n"
    malformed += b"!" + sha(malformed) + b"\n"
    try:
        decode(malformed, sha(malformed))
    except ValueError:
        checked(True, "uppercase rejected even if correctly rehashed")
    else:
        raise AssertionError("uppercase accepted")
    print(json.dumps(dict(controls=n, passed=n, actual_compiler_run=False, synthetic=True)))

def main():
    if len(sys.argv) == 2 and sys.argv[1] == "--self-test":
        self_test()
        return
    raise SystemExit("Research harness: run --self-test; integration caller supplies independently pinned bytes and plan to verify().")
if __name__ == "__main__":
    main()
