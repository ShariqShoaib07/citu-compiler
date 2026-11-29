"""The Citu runtime object: start-up code and the print routine.
It is linked with every program by the linker."""
from .objfile import ObjectFile


def runtime_object() -> ObjectFile:
    return ObjectFile(
        "runtime",
        exports=["_start", "__print"],
        externs=["main"],
        data=[],
        text=[
            ("label", "_start"),          # entry point: run main, then stop
            ("op", "CALL", "main"),
            ("op", "HALT", None),
            ("label", "__print"),         # prints the value on top of the stack
            ("op", "OUT", None),
            ("op", "RET", None),
        ],
    )
