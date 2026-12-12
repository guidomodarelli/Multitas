"""El sistema operativo libera la exclusión al finalizar el proceso, incluso tras un cierre abrupto."""

import os
from contextlib import contextmanager


@contextmanager
def exclusive(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+b") as stream:
        try:
            if os.name == "nt":
                import msvcrt

                stream.seek(0)
                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            raise RuntimeError("Otra operación utiliza estos datos. Reintentá al terminar.") from error
        yield
