try:
    import pyclamd
    print("pyclamd available")
except ImportError:
    print("pyclamd not available")

try:
    import yara
    print("yara available")
except ImportError:
    print("yara not available")