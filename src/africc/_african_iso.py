"""African ISO 639-3 code set used by the ``--accept any-african`` rule.

Seeded from the AfriCC corpus's own language coverage (the 256 languages the
corpus spans) plus the dialect/macrolanguage overlay members. AfroLID emits only
African labels, so at runtime its label inventory also counts as African; this
static set is what the GlotLID prediction is checked against.
"""
from __future__ import annotations

AFRICAN_ISO = frozenset({
    "ach", "ada", "adh", "adj", "aeb", "afr", "aka", "alz", "amf", "amh", "ann",
    "any", "apd", "arq", "ary", "arz", "avu", "bam", "bas", "bba", "bci", "bdh",
    "bem", "bim", "bin", "bom", "bqc", "bqj", "bsp", "bum", "bus", "cce", "chw",
    "cjk", "cop", "crs", "cwe", "cwt", "dag", "dga", "dhm", "did", "dik", "din",
    "dje", "dop", "dov", "dts", "dua", "dwr", "dyi", "dyo", "dyu", "efi", "eko",
    "ewe", "ewo", "fat", "ffm", "fip", "fon", "fub", "fue", "fuf", "fuh", "fuv",
    "gaa", "gaz", "gjn", "gmv", "gng", "gof", "gur", "guw", "gux", "guz", "gvl",
    "gwr", "hag", "hau", "her", "ibb", "ibo", "idu", "ikk", "ikw", "ish", "iso",
    "kab", "kam", "kbo", "kbp", "kby", "kcg", "kck", "kdc", "kde", "kdi", "kdl",
    "kea", "kik", "kin", "kmb", "kmy", "knc", "kng", "kon", "kpe", "kpo", "kqn",
    "kri", "ktu", "ktz", "kua", "kwn", "kwy", "kyq", "laj", "lam", "lgg", "lia",
    "lin", "loz", "lua", "lub", "lue", "lug", "lun", "luo", "lwg", "mas", "maw",
    "mck", "mdy", "men", "mfe", "mfi", "mfq", "mge", "mgh", "mhi", "mhw", "mif",
    "mlg", "mnk", "mos", "msc", "muh", "mur", "mwm", "mwn", "mxx", "myb", "myk",
    "naq", "nbl", "ndc", "nde", "ndo", "ngl", "nhr", "nin", "niq", "nmz", "nnb",
    "nnh", "nnw", "nqo", "nso", "nuj", "nus", "nya", "nyk", "nyn", "nyu", "nyy",
    "nzi", "orm", "pcm", "plt", "rcf", "rif", "ruf", "run", "sag", "sbd", "seh",
    "ses", "sgc", "sgw", "shi", "shk", "shu", "sid", "sil", "skg", "sna", "snf",
    "snw", "som", "sop", "sot", "spp", "srr", "ssw", "suk", "sus", "swa", "swb",
    "swc", "swh", "sxb", "sxw", "tap", "taq", "tbz", "tdx", "teo", "tig", "tir",
    "tiv", "tke", "tll", "tnr", "tod", "tog", "toi", "tsc", "tsn", "tso", "ttq",
    "tui", "tum", "twi", "tzm", "umb", "urh", "ven", "vid", "vmw", "vun", "wal",
    "wes", "wlx", "wmw", "wol", "xho", "xmv", "xog", "xon", "xsm", "yal", "yao",
    "yom", "yor", "zdj", "zne", "zul",
})

# Closely related varieties accepted as a positive match for one another
# (AfroLID overlay): a prediction of an accepted variety counts as agreement.
AFROLID_ACCEPT = {
    "swh": {"swh", "swc"},
    "zul": {"zul", "xho"},
    "xho": {"xho", "zul"},
    "sot": {"sot", "nso", "tsn"},
    "tsn": {"tsn", "sot"},
    "run": {"run", "kin"},
    "kin": {"kin", "run"},
    "aka": {"aka", "twi", "fat"},
    "bam": {"bam", "dyu"},
    "efi": {"efi", "ibo"},
}

# AfroLID cannot reliably separate Arabic dialects — treat as pivot-adjacent.
AFROLID_SKIP = frozenset({"arz", "ary", "arq", "aeb", "apd"})


def is_african(iso):
    """True if an ISO 639-3 code is in the African set."""
    return bool(iso) and iso in AFRICAN_ISO
