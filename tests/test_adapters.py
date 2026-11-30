import unittest
from unittest.mock import Mock

from hybridops.adapters import CloudTarget, OverflowAdapter, TrafficRouter, require_aws_opt_in


class AwsApprovalGateTests(unittest.TestCase):
    def valid_options(self):
        return {
            "mode": "aws",
            "enabled": True,
            "profile": "hybridops-demo",
            "image": "docker.io/example/hybridops-portfolio:104",
            "operator_approved": True,
        }

    def test_default_simulation_and_disabled_aws_fail_closed(self):
        options = self.valid_options()
        options.update(mode="simulate", enabled=False, operator_approved=False)
        with self.assertRaises(PermissionError):
            require_aws_opt_in(**options)

    def test_default_aws_profile_and_missing_image_are_rejected(self):
        options = self.valid_options()
        options["profile"] = "default"
        with self.assertRaises(PermissionError):
            require_aws_opt_in(**options)
        options = self.valid_options()
        options["image"] = "docker.io/example/CHANGE_ME"
        with self.assertRaises(ValueError):
            require_aws_opt_in(**options)

    def test_unapproved_billable_action_is_rejected(self):
        options = self.valid_options()
        options["operator_approved"] = False
        with self.assertRaises(PermissionError):
            require_aws_opt_in(**options)

    def test_explicit_complete_opt_in_passes(self):
        require_aws_opt_in(**self.valid_options())

    def test_contracts_are_mockable_without_cloud_calls(self):
        cloud = Mock(spec=OverflowAdapter)
        router = Mock(spec=TrafficRouter)
        target = CloudTarget("i-demo", "http://203.0.113.5", "image:104")
        cloud.provision.return_value = target
        cloud.wait_until_healthy.return_value = True
        created = cloud.provision("image:104")
        self.assertTrue(cloud.wait_until_healthy(created, 60))
        router.activate(created)
        self.assertEqual(created, target)
        cloud.provision.assert_called_once_with("image:104")
        router.activate.assert_called_once_with(target)
        cloud.destroy.assert_not_called()


if __name__ == "__main__":
    unittest.main()
