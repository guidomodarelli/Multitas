"""El sistema operativo libera la exclusión al finalizar el proceso, incluso tras un cierre abrupto."""

import errno
import os
import time
from contextlib import contextmanager


class BusyError(RuntimeError):
    """Otro proceso conserva el bloqueo del sistema operativo."""


@contextmanager
def exclusive(path, *, wait_seconds=0):
    """Esperar solo en operaciones que lo soliciten. Nunca eliminar el archivo de otro proceso."""
    deadline = time.monotonic() + wait_seconds
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+b") as stream:
        while True:
            try:
                if os.name == "nt":
                    import msvcrt

                    stream.seek(0)
                    msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl

                    fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError as error:
                if error.errno not in (errno.EAGAIN, errno.EACCES, errno.EDEADLK):
                    raise
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise BusyError("Otra operación utiliza estos datos. Reintentá al terminar.") from error
                time.sleep(min(0.1, remaining))
        yield
