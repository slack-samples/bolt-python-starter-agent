from thread_context.runs import RunStore


class TestRunStore:
    def test_a_stop_ends_runs_from_before_it_and_leaves_newer_runs(self):
        runs = RunStore()
        earlier = runs.start("C123", "1.0", "2.0")
        newer = runs.start("C123", "1.0", "4.0")

        runs.stop_before("C123", "1.0", "3.0")

        assert earlier.is_set()
        assert not newer.is_set()
