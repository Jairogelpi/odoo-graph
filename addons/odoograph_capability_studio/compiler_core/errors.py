from dataclasses import dataclass


@dataclass(frozen=True)
class Diagnostic:
    code: str
    path: str
    message: str


class CompilationError(ValueError):
    def __init__(self, code, path, message):
        self.diagnostics = (Diagnostic(code, path, message),)
        super().__init__(f"{path}: {message}")


def fail(code, path, message):
    raise CompilationError(code, path, message)
