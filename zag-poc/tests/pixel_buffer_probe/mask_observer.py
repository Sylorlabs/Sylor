"""Negative control for moving normalization across a non-ring observer."""

def observed(r, g, b, a, normalize):
    # One iteration. The blue update observes old green.
    rr = (r * 9) & 255
    gg = (g * g + r * 3 + 17) & 255
    bb = (b * (g + 7) - a + 131) & 65535
    if normalize:
        bb &= 255
    # This effect uses the *magnitude* of the current byte, not a residue.
    if bb >= 128:
        bb = bb // 2 + 17
    return bytes((rr, gg, bb & 255, a))

args = (0, 13, 251, 17)
assert observed(*args, True).hex() == '00ba0e11'
assert observed(*args, False).hex() == '00ba1811'
print('PASS observer witness rejects moving byte normalization past the threshold')
