"""Example: python mirror_cli.py 0.24999 4 1 4 --direction times"""
import argparse
from phimirror import Tape, block, halo

def main():
    parser=argparse.ArgumentParser(description="Exact local multiplication/division window")
    parser.add_argument("literal")
    parser.add_argument("multiplier",type=int)
    parser.add_argument("start",type=int,help="0 is units; 1 is first fractional digit")
    parser.add_argument("length",type=int)
    parser.add_argument("--base",type=int,default=10)
    parser.add_argument("--direction",choices=("times","divide"),default="times")
    parser.add_argument("--prefix",action="store_true",help="unknown tail; refuse missing digits")
    ns=parser.parse_args()
    try:
        answer=block(Tape.literal(ns.literal,ns.base,not ns.prefix),ns.multiplier,ns.start,ns.length,ns.direction)
        print(f"{answer} (halo {halo(ns.base,ns.multiplier)}, direction {ns.direction})")
    except ValueError as e:
        parser.error(str(e))
if __name__=="__main__":main()
