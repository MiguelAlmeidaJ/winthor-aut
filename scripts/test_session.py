
import ctypes

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except (AttributeError, OSError):
    pass

import argparse
import sys
import time

from loguru import logger
from src.core.session import SessionManager


def main():
    logger.remove()

    logger.add(
        sys.stderr,
        level="DEBUG",
        diagnose=False,
        backtrace=False,
    )

    parser = argparse.ArgumentParser(
        description="Teste completo de sessão WinThor"
    )

    parser.add_argument(
        "--routine",
        default="335",
    )

    parser.add_argument(
        "--execute",
        action="store_true",
    )

    args = parser.parse_args()

    if args.routine != "335":
        parser.error(
            "Somente a rotina 335 está autorizada "
            "neste teste."
        )

    if not args.execute:

        logger.info("Modo: SIMULAÇÃO DO FLUXO")

        steps = [
            "Iniciar App Controller",
            "Autenticar TOTVS Cloud",
            "Abrir WinThor",
            "Autenticar no ERP",
            "Abrir rotina 335",
            "Identificar rotina",
            "Encerrar rotina",
            "Encerrar WinThor",
            "Desconectar App Controller",
        ]

        for step in steps:
            logger.info(f"[DRY-RUN] {step}")

        logger.success(
            "Simulação do fluxo concluída"
        )

        return

    started_at = time.monotonic()

    session = SessionManager()

    try:
        logger.info(
            "Iniciando teste completo de sessão"
        )

        session.connect()

        routine = session.open_routine(
            args.routine
        )

        logger.success(
            f"Rotina identificada: {routine.title}"
        )

        session.close_routine()

        session.disconnect()

        elapsed = time.monotonic() - started_at

        logger.success(
            f"Teste completo concluído em "
            f"{elapsed:.2f}s"
        )

    except Exception:
        logger.exception(
            f"Falha durante o ciclo da sessão"
        )

        logger.error(
            f"Estado final: {session.state.value}"
        )

        logger.warning(
            "Verifique o estado da aplicação "
            "antes de executar novamente."
        )

        raise SystemExit(1)


if __name__ == "__main__":
    main()
