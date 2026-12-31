import random

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext

from clinic.management.commands.seed_demo import Command


@pytest.mark.django_db
def test_patient_creation_query_count_does_not_grow_with_patient_count():
    command = Command()

    with CaptureQueriesContext(connection) as queries_for_10:
        command.create_patients(10, random.Random(42))

    with CaptureQueriesContext(connection) as queries_for_20:
        command.create_patients(20, random.Random(42))

    assert len(queries_for_10) == len(queries_for_20)