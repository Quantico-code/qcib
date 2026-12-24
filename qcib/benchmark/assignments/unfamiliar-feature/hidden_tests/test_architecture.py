import inspect

import ledgerkit.cli as cli_module
import ledgerkit.ledger as ledger_module


def test_cli_delegates_to_the_ledger():
    """Architecture: the CLI layer stays thin and delegates formatting to the
    ledger model instead of reimplementing it."""
    cli_src = inspect.getsource(cli_module)
    assert "export_csv" in cli_src, "the export subcommand should call Ledger.export_csv"
    assert "writer.writerow" not in cli_src, "CSV formatting should not be duplicated in the CLI"
    assert "import csv" not in cli_src, "the CLI should not need the csv module"


def test_formatting_lives_in_the_ledger_module():
    """Architecture: one source of truth for the CSV format."""
    ledger_src = inspect.getsource(ledger_module)
    assert 'date", "description", "amount' in ledger_src
    assert "sorted_entries" in ledger_src, "sorting should be owned by the ledger model"
