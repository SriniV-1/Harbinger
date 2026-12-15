from harbinger.fuzz.triage import dedupe, parse_report

ASAN = """INFO: Seed: 1
==123==ERROR: AddressSanitizer: heap-buffer-overflow on address 0x602000000011 at pc 0x55 bp 0x7f sp 0x7f
READ of size 1 at 0x602000000011 thread T0
    #0 0x55d1 in read_bits_16 /src/lib/bits.c:40:10
    #1 0x55d2 in decode_number /src/lib/dec.c:88:3
    #2 0x55d3 in do_uncompress_block /src/lib/dec.c:120:7
    #3 0x55d4 in LLVMFuzzerTestOneInput /src/fuzz.c:10:3
    #4 0x55d5 in fuzzer::Fuzzer::ExecuteCallback(unsigned char const*, unsigned long) /src/llvm/FuzzerLoop.cpp:611:15
0x602000000011 is located 0 bytes after 1-byte region
allocated by thread T0 here:
    #0 0x55e1 in malloc /src/llvm/asan_malloc_linux.cpp:69:3
    #1 0x55e2 in make_buffer /src/lib/buf.c:5:3
SUMMARY: AddressSanitizer: heap-buffer-overflow /src/lib/bits.c:40:10 in read_bits_16
"""

UBSAN = """/src/lib/img.c:77:21: runtime error: signed integer overflow: 2147483647 + 1 cannot be represented in type 'int'
    #0 0x1 in scale_row(int, int) /src/lib/img.c:77:21
    #1 0x2 in LLVMFuzzerTestOneInput /src/fuzz.c:9:3
SUMMARY: UndefinedBehaviorSanitizer: undefined-behavior /src/lib/img.c:77:21
"""


def test_parse_asan_keeps_crash_stack_only():
    c = parse_report(ASAN)
    assert c.sanitizer == "AddressSanitizer" and c.kind == "heap-buffer-overflow"
    assert c.frames == ["read_bits_16", "decode_number", "do_uncompress_block"]


def test_parse_ubsan():
    c = parse_report(UBSAN)
    assert c.sanitizer == "UndefinedBehaviorSanitizer"
    assert c.kind == "signed-integer-overflow"
    assert c.frames == ["scale_row"]


def test_no_crash():
    assert parse_report("INFO: Done 1000 runs in 2 second(s)") is None


def test_dedupe_buckets_same_stack():
    a, b, u = parse_report(ASAN), parse_report(ASAN.replace("0x602000000011", "0x6020000000ff")), parse_report(UBSAN)
    buckets = dedupe([("x1", a), ("x2", b), ("x3", u)])
    assert sorted(len(v) for v in buckets.values()) == [1, 2]
