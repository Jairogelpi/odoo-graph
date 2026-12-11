"""Pure-Python Capability Compiler core. This package has no Odoo dependency."""

from .compiler import CompilerPolicy, FieldSpec, ModelSpec, compile_source
from .errors import CompilationError, Diagnostic
from .interpreter import Interpreter, ReadAdapter, interpret
from .parser import load_source

__all__ = [
    "CompilationError",
    "CompilerPolicy",
    "Diagnostic",
    "FieldSpec",
    "Interpreter",
    "ModelSpec",
    "ReadAdapter",
    "compile_source",
    "interpret",
    "load_source",
]
