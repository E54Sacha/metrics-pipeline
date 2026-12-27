from datetime import date

import pytest

from pipeline.sources import barometer

HEADER = ("jour,alternances,stages,entreprises_alternance,entreprises_stage,"
          "alternances_rapprochees,alternances_absentes_lba,part_absente_lba_pct\n")


def test_reads_every_day_even_when_the_comparison_columns_are_empty():
    found = barometer.parse(HEADER + "2026-12-21,820,4036,181,419,913,883,97\n2026-12-22,813,3991,187,414,,,\n")
    assert len(found) == 8
    assert {(m.metric, m.value) for m in found if m.day == date(2026, 12, 22)} == {
        ("apprenticeships", 813), ("internships", 3991),
        ("apprenticeship_companies", 187), ("internship_companies", 414),
    }
    assert {(m.source, m.project) for m in found} == {("barometer", "france")}


@pytest.mark.parametrize("text", [
    "<html>Site en maintenance</html>",
    "jour,alternances\n2026-12-22,813\n",  # a column was renamed or removed
    HEADER + "2026-12-22,813,beaucoup,187,414,,,\n",
])
def test_a_changed_file_is_an_error_not_wrong_numbers(text):
    with pytest.raises(ValueError):
        barometer.parse(text)
