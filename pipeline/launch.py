"""Read execution allowance interactively and keep selected work only in memory."""
import argparse
from pathlib import Path

from engine.api import read
from batch_worker import work

PIPELINE = Path(__file__).resolve().parent


def main():
    models = read(PIPELINE / 'models.json')
    cases = read(PIPELINE / 'cases.json')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model', choices=list(models), required=True)
    parser.add_argument('--case', choices=list(cases), action='append', dest='cases')
    parser.add_argument('--method', choices=['Card', 'RAG', 'KG'], action='append', dest='methods')
    parser.add_argument('--workers', type=int, default=4)
    args = parser.parse_args()
    allowance = int(input('각 물리문제·방법의 실행 횟수를 입력하세요: ').strip())
    if allowance <= 0 or args.workers <= 0:
        raise ValueError('Execution allowance and concurrency must be positive.')
    chosen_cases = list(dict.fromkeys(args.cases or cases))
    chosen_methods = list(dict.fromkeys(args.methods or ['Card', 'RAG', 'KG']))
    selection = [{'case': case, 'method': method, 'model': args.model}
                 for _ in range(allowance) for case in chosen_cases for method in chosen_methods]
    control = PIPELINE / '.control' / models[args.model]['result_folder']
    control.mkdir(parents=True, exist_ok=True)
    work(selection, control / 'controller.json', control / 'controller.lock', workers=args.workers)


if __name__ == '__main__':
    main()
