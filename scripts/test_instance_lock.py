
import argparse
import subprocess
import sys
import uuid

from loguru import logger

from src.core.instance_lock import (
    InstanceLock,
    InstanceAlreadyRunningError,
)


def run_probe(name):

    try:

        with InstanceLock(name):

            logger.success(
                "Processo secundário adquiriu o mutex"
            )

            return 0

    except InstanceAlreadyRunningError:

        logger.warning(
            "Processo secundário bloqueado"
        )

        return 10


def start_probe(name):

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "scripts.test_instance_lock",
            "--probe",
            "--name",
            name,
        ],
        timeout=15,
        check=False,
    )

    return result.returncode


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--probe",
        action="store_true",
    )

    parser.add_argument("--name")

    args = parser.parse_args()

    if args.probe:

        return run_probe(args.name)

    name = (
        r"Global\WinThorWorkerTest_"
        + uuid.uuid4().hex
    )

    with InstanceLock(name) as lock:

        assert lock.acquired

        logger.success(
            "Cenário 1: instância principal autorizada"
        )

        result = start_probe(name)

        assert result == 10, (
            "Segunda instância deveria ser bloqueada"
        )

        logger.success(
            "Cenário 2: segunda instância bloqueada"
        )

    result = start_probe(name)

    assert result == 0, (
        "Mutex não foi liberado corretamente"
    )

    logger.success(
        "Cenário 3: nova instância autorizada "
        "após liberação"
    )

    logger.success(
        "Todos os testes de exclusividade passaram"
    )

    return 0


if __name__ == "__main__":

    sys.exit(main())
