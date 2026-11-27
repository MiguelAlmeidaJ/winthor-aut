
import win32event
import win32api

from loguru import logger


class InstanceAlreadyRunningError(RuntimeError):
    pass


class InstanceLock:

    DEFAULT_NAME = r"Global\WinThorWorker"

    def __init__(self, name=None):

        self.name = name or self.DEFAULT_NAME
        self.handle = None
        self.acquired = False
        self.abandoned = False

    def acquire(self):

        if self.handle is not None:
            raise RuntimeError(
                "Mutex já inicializado"
            )

        self.handle = win32event.CreateMutex(
            None,
            False,
            self.name,
        )

        try:

            result = win32event.WaitForSingleObject(
                self.handle,
                0,
            )

            if result == win32event.WAIT_TIMEOUT:

                raise InstanceAlreadyRunningError(
                    "Outra instância do worker "
                    "já está em execução"
                )

            if result == win32event.WAIT_ABANDONED:

                self.acquired = True
                self.abandoned = True

                logger.warning(
                    "Mutex abandonado detectado. "
                    "Verificação de recuperação necessária."
                )

            elif result == win32event.WAIT_OBJECT_0:

                self.acquired = True

            else:

                raise RuntimeError(
                    f"Resultado inesperado do mutex: {result}"
                )

            logger.success(
                "Bloqueio exclusivo adquirido"
            )

            return self

        except BaseException:

            win32api.CloseHandle(self.handle)

            self.handle = None

            raise

    def release(self):

        if self.handle is None:
            return

        try:

            if self.acquired:

                win32event.ReleaseMutex(
                    self.handle
                )

                logger.info(
                    "Bloqueio exclusivo liberado"
                )

        finally:

            win32api.CloseHandle(
                self.handle
            )

            self.handle = None
            self.acquired = False
            self.abandoned = False

    def __enter__(self):

        return self.acquire()

    def __exit__(
        self,
        exc_type,
        exc_value,
        traceback,
    ):

        self.release()

        return False
