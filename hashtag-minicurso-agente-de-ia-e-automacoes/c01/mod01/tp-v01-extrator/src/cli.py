"""Interface CLI para leitura de entradas, saída JSON e registro de falhas."""

import json
import sys
from datetime import datetime, timezone
from enum import IntEnum
from pathlib import Path
from typing import Optional

import typer
from dotenv import load_dotenv
from pydantic import ValidationError

from src.extractor import extract_ticket
from src.validator import RawTicketInput


class ExitCode(IntEnum):
    """Códigos de saída do processo CLI."""

    SUCCESS = 0
    INPUT_ERROR = 1
    VALIDATION_ERROR = 2
    UNRECOVERABLE_ERROR = 3


app = typer.Typer(help="CLI extractor for unstructured support tickets using Gemini + Pydantic.")


def _write_dead_letter(
    dead_letter_path: Path,
    raw_input: str,
    error_type: str,
    error_details: str,
) -> None:
    """Salva falhas irrecuperáveis em formato JSONL."""
    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "error_type": error_type,
        "error_details": error_details,
        "raw_input": raw_input,
    }
    with dead_letter_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


@app.command()
def run(
    file: Optional[Path] = typer.Option(
        None,
        "--file",
        "-f",
        help="Path to a .txt file containing the raw email or ticket.",
    ),
    dead_letter: Path = typer.Option(
        Path("dead_letter.jsonl"),
        "--dead-letter",
        help="Path to the JSONL file for unrecoverable failures.",
    ),
) -> None:
    """Lê um arquivo .txt ou stdin, extrai o JSON e exibe a telemetria."""
    load_dotenv()

    if file is not None:
        if not file.exists():
            typer.secho(f"Error: File '{file}' not found.", fg=typer.colors.RED, err=True)
            raise typer.Exit(code=ExitCode.INPUT_ERROR)
        raw_text = file.read_text(encoding="utf-8").strip()
    elif not sys.stdin.isatty():
        raw_text = sys.stdin.read().strip()
    else:
        typer.secho(
            "Error: Provide an input file with --file or pipe text via stdin.",
            fg=typer.colors.RED,
            err=True,
        )
        raise typer.Exit(code=ExitCode.INPUT_ERROR)

    if not raw_text:
        typer.secho("Error: Input text is empty.", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=ExitCode.INPUT_ERROR)

    try:
        # 1. Barreira determinística na entrada (custo zero de tokens e latência)
        validated_input = RawTicketInput(raw_text=raw_text)

        # 2. Chamada ao LLM + validação estrita de saída
        extracted, telemetry = extract_ticket(validated_input.raw_text)

        # Imprime o JSON validado no stdout
        typer.echo(extracted.model_dump_json(indent=2))

        # Imprime a telemetria no stderr
        typer.secho("\n--- Telemetry Summary ---", fg=typer.colors.CYAN, err=True)
        typer.secho(f"Model: {telemetry.model}", fg=typer.colors.CYAN, err=True)
        typer.secho(f"Latency: {telemetry.latency_ms} ms", fg=typer.colors.CYAN, err=True)
        typer.secho(
            f"Tokens (prompt/completion/total): "
            f"{telemetry.prompt_tokens} / {telemetry.completion_tokens} / {telemetry.total_tokens}",
            fg=typer.colors.CYAN,
            err=True,
        )

    except ValidationError as exc:
        _write_dead_letter(dead_letter, raw_text, "PydanticValidationError", exc.json())
        typer.secho(
            f"Validation failed. Event logged to {dead_letter}.",
            fg=typer.colors.RED,
            err=True,
        )
        raise typer.Exit(code=ExitCode.VALIDATION_ERROR)

    except Exception as exc:
        _write_dead_letter(dead_letter, raw_text, type(exc).__name__, str(exc))
        typer.secho(
            f"Unrecoverable error ({type(exc).__name__}). Event logged to {dead_letter}.",
            fg=typer.colors.RED,
            err=True,
        )
        raise typer.Exit(code=ExitCode.UNRECOVERABLE_ERROR)


if __name__ == "__main__":
    app()
