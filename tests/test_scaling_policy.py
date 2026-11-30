"""Unit tests use synthetic fixture samples; they are not host measurements."""
import io
import json
import unittest
from unittest.mock import patch

from scale_controller import (
    WINDOWS_MEMORY_FREE_METRIC,
    WINDOWS_MEMORY_PROFILE,
    WINDOWS_MEMORY_TOTAL_METRIC,
    PolicyConfig,
    ScalingPolicy,
    memory_percent,
    prometheus_sample,
)


def make_policy(**overrides):
    settings = {
        "scale_out_percent": 40,
        "scale_in_percent": 30,
        "scale_out_seconds": 30,
        "scale_in_seconds": 60,
        "cooldown_seconds": 10,
        "max_overflow_instances": 1,
        "minimum_samples": 3,
    }
    settings.update(overrides)
    return ScalingPolicy(PolicyConfig(**settings))


def prometheus_response(timestamp, value):
    payload = {"status": "success", "data": {"result": [{"value": [timestamp, str(value)]}]}}
    return io.BytesIO(json.dumps(payload).encode("utf-8"))


class MemoryScalingPolicyTests(unittest.TestCase):
    def test_windows_memory_profile_uses_required_metrics(self):
        self.assertEqual(WINDOWS_MEMORY_PROFILE,
                         ("windows_memory_physical_free_bytes", "windows_memory_physical_total_bytes"))
        self.assertEqual(WINDOWS_MEMORY_FREE_METRIC, WINDOWS_MEMORY_PROFILE[0])
        self.assertEqual(WINDOWS_MEMORY_TOTAL_METRIC, WINDOWS_MEMORY_PROFILE[1])

    def test_required_threshold_boundary_values(self):
        for value in (39, 40, 31, 30):
            with self.subTest(memory_percent=value):
                policy = make_policy()
                for now in range(0, 61, 5):
                    self.assertEqual(policy.observe(value, now), [])
                self.assertEqual(policy.state, "HOME_ONLY")

        high = make_policy()
        self.assertEqual(high.observe(41, 0), [])
        self.assertIsNotNone(high.high_since)
        low = make_policy()
        self.assertEqual(low.observe(29, 0), [])
        self.assertIsNotNone(low.low_since)

    def test_41_percent_must_be_sustained_for_30_seconds(self):
        policy = make_policy()
        for now in range(0, 30, 5):
            self.assertEqual(policy.observe(41, now), [])
        self.assertEqual(policy.state, "HOME_ONLY")
        self.assertEqual(policy.observe(41, 30), ["SCALE_OUT_REQUIRED", "PROVISIONING_SIMULATED"])

    def test_35_percent_is_home_only_and_resets_high_window(self):
        policy = make_policy()
        policy.observe(41, 0)
        policy.observe(41, 5)
        self.assertEqual(policy.observe(35, 10), [])
        self.assertIsNone(policy.high_since)
        self.assertEqual(policy.state, "HOME_ONLY")

    def test_acceptance_flow_scale_out_health_scale_in_home(self):
        # Deterministic synthetic unit-test fixtures only; these are not observed metrics.
        policy = make_policy()
        self.assertEqual(policy.observe(35, 0), [])
        for now in range(5, 36, 5):
            decisions = policy.observe(45, now)
        self.assertEqual(decisions, ["SCALE_OUT_REQUIRED", "PROVISIONING_SIMULATED"])
        self.assertEqual(policy.observe(45, 40), ["CLOUD_TARGET_HEALTHY_SIMULATED"])
        self.assertEqual(policy.observe(45, 45), ["HYBRID_ACTIVE_SIMULATED"])

        for now in range(50, 110, 5):
            self.assertEqual(policy.observe(25, now), [])
        self.assertEqual(policy.observe(25, 110), ["SCALE_IN_REQUIRED", "DRAINING_SIMULATED"])
        self.assertEqual(policy.observe(25, 115), ["HOME_ONLY_AFTER_SCALE_IN_SIMULATED"])
        self.assertEqual(policy.observe(25, 120), [])
        self.assertEqual(policy.state, "HOME_ONLY")
        self.assertEqual(policy.overflow_instances, 0)

    def test_hysteresis_middle_band_resets_sustained_windows(self):
        policy = make_policy()
        policy.observe(41, 0)
        policy.observe(41, 10)
        self.assertEqual(policy.observe(40, 15), [])
        self.assertEqual(policy.observe(41, 20), [])
        self.assertEqual(policy.observe(41, 45), [])
        self.assertEqual(policy.state, "HOME_ONLY")

    def test_missing_metrics_reset_windows_and_never_trigger_scale_in(self):
        policy = make_policy()
        policy.observe(41, 0)
        policy.observe(41, 10)
        policy.missing_sample()
        self.assertEqual(policy.observe(41, 30), [])
        self.assertEqual(policy.observe(41, 55), [])
        self.assertEqual(policy.state, "HOME_ONLY")

        policy = make_policy()
        for now in range(0, 31, 5):
            policy.observe(45, now)
        policy.observe(45, 35)
        policy.observe(45, 40)
        policy.observe(45, 45)
        self.assertEqual(policy.state, "HYBRID_ACTIVE_SIMULATED")
        policy.observe(25, 50)
        policy.missing_sample()
        for now in range(60, 120, 5):
            self.assertEqual(policy.observe(25, now), [])
        self.assertEqual(policy.state, "HYBRID_ACTIVE_SIMULATED")

    def test_cooldown_and_instance_safety_limit_are_retained(self):
        policy = make_policy(cooldown_seconds=600, max_overflow_instances=1)
        for now in range(0, 31, 5):
            policy.observe(45, now)
        policy.observe(45, 35)
        policy.observe(45, 40)
        policy.observe(45, 45)
        for now in range(50, 111, 5):
            policy.observe(25, now)
        self.assertEqual(policy.state, "HYBRID_ACTIVE_SIMULATED")
        self.assertEqual(policy.overflow_instances, 1)

    def test_invalid_percent_or_timestamp_resets_windows(self):
        policy = make_policy()
        policy.observe(41, 0)
        for invalid in (-1, 101, float("nan"), float("inf")):
            with self.subTest(invalid=invalid):
                with self.assertRaises(ValueError):
                    policy.observe(invalid, 1)
                self.assertIsNone(policy.high_since)
        with self.assertRaises(ValueError):
            policy.observe(41, float("nan"))

    def test_invalid_policy_configuration_rejected(self):
        with self.assertRaises(ValueError):
            PolicyConfig(scale_in_percent=40, scale_out_percent=40)
        with self.assertRaises(ValueError):
            PolicyConfig(max_overflow_instances=0)
        with self.assertRaises(ValueError):
            PolicyConfig(minimum_samples=0)


class PrometheusMemoryMetricTests(unittest.TestCase):
    @patch("scale_controller.time.time", return_value=1000.0)
    @patch("scale_controller.urllib.request.urlopen")
    def test_calculates_memory_percent_and_uses_both_metrics(self, mock_urlopen, _clock):
        mock_urlopen.side_effect = [prometheus_response(995, 650), prometheus_response(994, 1000)]
        self.assertEqual(memory_percent("http://prometheus:9090", *WINDOWS_MEMORY_PROFILE), (35.0, 6.0))
        self.assertEqual(mock_urlopen.call_count, 2)
        self.assertIn("windows_memory_physical_free_bytes", mock_urlopen.call_args_list[0].args[0].full_url)
        self.assertIn("windows_memory_physical_total_bytes", mock_urlopen.call_args_list[1].args[0].full_url)

    @patch("scale_controller.time.time", return_value=1000.0)
    @patch("scale_controller.urllib.request.urlopen")
    def test_custom_memory_metric_names_are_supported(self, mock_urlopen, _clock):
        mock_urlopen.side_effect = [prometheus_response(999, 700), prometheus_response(999, 1000)]
        self.assertEqual(memory_percent("http://prometheus:9090", "custom_free_bytes", "custom_total_bytes"),
                         (30.0, 1.0))
        self.assertIn("custom_free_bytes", mock_urlopen.call_args_list[0].args[0].full_url)
        self.assertIn("custom_total_bytes", mock_urlopen.call_args_list[1].args[0].full_url)

    @patch("scale_controller.time.time", return_value=1000.0)
    @patch("scale_controller.urllib.request.urlopen")
    def test_missing_free_or_total_metric_is_rejected(self, mock_urlopen, _clock):
        missing = io.BytesIO(json.dumps({"status": "success", "data": {"result": []}}).encode())
        mock_urlopen.side_effect = [missing]
        with self.assertRaisesRegex(RuntimeError, "no samples"):
            memory_percent("http://prometheus:9090", *WINDOWS_MEMORY_PROFILE)
        mock_urlopen.side_effect = [prometheus_response(999, 650), missing]
        with self.assertRaisesRegex(RuntimeError, "no samples"):
            memory_percent("http://prometheus:9090", *WINDOWS_MEMORY_PROFILE)

    @patch("scale_controller.time.time", return_value=1000.0)
    @patch("scale_controller.urllib.request.urlopen")
    def test_stale_free_or_total_metric_is_rejected(self, mock_urlopen, _clock):
        mock_urlopen.side_effect = [prometheus_response(900, 650)]
        with self.assertRaisesRegex(RuntimeError, "stale"):
            memory_percent("http://prometheus:9090", *WINDOWS_MEMORY_PROFILE, max_age_seconds=30)
        mock_urlopen.side_effect = [prometheus_response(999, 650), prometheus_response(900, 1000)]
        with self.assertRaisesRegex(RuntimeError, "stale"):
            memory_percent("http://prometheus:9090", *WINDOWS_MEMORY_PROFILE, max_age_seconds=30)

    @patch("scale_controller.time.time", return_value=1000.0)
    @patch("scale_controller.urllib.request.urlopen")
    def test_rejects_nonnumeric_infinite_and_invalid_metric_values(self, mock_urlopen, _clock):
        for bad in ("not-a-number", "NaN", "Infinity", -1):
            with self.subTest(value=bad):
                mock_urlopen.side_effect = [prometheus_response(999, bad)]
                with self.assertRaises(RuntimeError):
                    memory_percent("http://prometheus:9090", *WINDOWS_MEMORY_PROFILE)
        mock_urlopen.side_effect = [prometheus_response(999, 1001), prometheus_response(999, 1000)]
        with self.assertRaisesRegex(RuntimeError, "valid range"):
            memory_percent("http://prometheus:9090", *WINDOWS_MEMORY_PROFILE)
        mock_urlopen.side_effect = [prometheus_response(999, 0), prometheus_response(999, 0)]
        with self.assertRaisesRegex(RuntimeError, "greater than zero"):
            memory_percent("http://prometheus:9090", *WINDOWS_MEMORY_PROFILE)

    @patch("scale_controller.time.time", return_value=1000.0)
    @patch("scale_controller.urllib.request.urlopen")
    def test_non_numeric_timestamp_rejected(self, mock_urlopen, _clock):
        mock_urlopen.return_value = prometheus_response("bad-time", 650)
        with self.assertRaisesRegex(RuntimeError, "malformed"):
            prometheus_sample("http://prometheus:9090", WINDOWS_MEMORY_FREE_METRIC)

    @patch("scale_controller.time.time", return_value=1000.0)
    @patch("scale_controller.urllib.request.urlopen")
    def test_future_timestamp_rejected(self, mock_urlopen, _clock):
        mock_urlopen.return_value = prometheus_response(1002, 650)
        with self.assertRaisesRegex(RuntimeError, "future"):
            prometheus_sample("http://prometheus:9090", WINDOWS_MEMORY_FREE_METRIC)


if __name__ == "__main__":
    unittest.main()
