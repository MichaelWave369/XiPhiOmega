"""Focused comparator controls; full corpus comparison occurs in the matrix."""
from emet_portability import compare, oscillator

def refused(fn):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError("expected refusal")

def main():
    compare({"events":[[1,2,3]],"signature":"abc"},{"signature":"abc","events":[[1,2,3]]})
    refused(lambda: compare({"events":[1]},{"events":[2]}))
    refused(lambda: compare({"events":[1]},{"events":[True]}))
    refused(lambda: compare({"signature":"abc"},{"signature":"abd"}))
    refused(lambda: compare([1],[1,2]))
    oscillator({"q":[1,0],"t":1},{"q":[1+1e-12,0.0],"t":1})
    refused(lambda: oscillator({"q":[1]},{"q":[1+1e-8]}))
    refused(lambda: oscillator({"q":[0]},{"q":[float("nan")]}))
    refused(lambda: oscillator({"t":1},{"t":1+1e-12}))
    refused(lambda: oscillator({"fixture":{"id":"a"}},{"fixture":{"id":"b"}}))
    print("EMET portability: 2 positive controls and 8 refusal controls passed")

if __name__=="__main__":
    main()
