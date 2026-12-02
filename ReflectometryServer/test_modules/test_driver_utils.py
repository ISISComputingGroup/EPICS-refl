import unittest

from server_common.channel_access import AlarmSeverity, AlarmStatus

from ReflectometryServer.beamline import Beamline, BeamlineMode
from ReflectometryServer.ChannelAccess.driver_utils import DriverParamHelper
from ReflectometryServer.ChannelAccess.pv_manager import PVManager
from ReflectometryServer.parameters import EnumParameter, ParameterUpdateBase
from ReflectometryServer.test_modules.utils import contains_in_any_order


class TestDriverUtils(unittest.TestCase):
    def setUp(self) -> None:
        self.param_name = "ENUM"
        self.pvname = f"PARAM:{self.param_name}"
        self.opt1 = "opt1"
        options = [self.opt1, "opt2"]
        self.index_of_opt1 = 0
        self.param = EnumParameter(self.param_name, options)
        bl = Beamline([], [self.param], [], [BeamlineMode("mode", [])])

        pvmanager = PVManager()
        pvmanager.set_beamline(bl)

        self.driver_helper = DriverParamHelper(pvmanager, bl)

    def test_GIVEN_enum_param_WHEN_set_from_pv_THEN_parameter_is_set(self):
        self.driver_helper.param_write(f"{self.pvname}:SP", self.index_of_opt1)

        assert self.param.sp == self.opt1

    def test_GIVEN_enum_param_WHEN_get_monitor_updates_THEN_all_pvs_and_values_returned(self):
        result = list(self.driver_helper.get_param_monitor_updates())

        pvname = self.pvname
        index_of_opt1 = self.index_of_opt1
        assert contains_in_any_order(
            result,
            [
                (f"{pvname}", index_of_opt1, None, None),
                (f"{pvname}:SP", index_of_opt1, AlarmSeverity.No, AlarmSeverity.No),
                (f"{pvname}:SP:RBV", index_of_opt1, AlarmSeverity.No, AlarmSeverity.No),
                (
                    f"{pvname}:SP_NO_ACTION",
                    index_of_opt1,
                    AlarmSeverity.No,
                    AlarmSeverity.No,
                ),
                (f"{pvname}:CHANGED", False, AlarmSeverity.No, AlarmSeverity.No),
                (f"{pvname}:ACTION", 0, AlarmSeverity.No, AlarmSeverity.No),
                (f"{pvname}:RBV:AT_SP", True, AlarmSeverity.No, AlarmSeverity.No),
                (f"{pvname}:LOCKED", False, AlarmSeverity.No, AlarmSeverity.No),
                (f"{pvname}:READ_ONLY", False, AlarmSeverity.No, AlarmSeverity.No),
            ],
        )

    def test_GIVEN_enum_param_WHEN_update_event_processed_using_get_param_update_from_event_THEN_fields_(
        self,
    ):
        expected_severity = AlarmSeverity.Major
        expected_status = AlarmStatus.HiHi
        update = ParameterUpdateBase(self.opt1, expected_severity, expected_status)

        result_name, result_value, result_severity, result_status = (
            self.driver_helper.get_param_update_from_event(
                self.pvname, self.param.parameter_type, update
            )
        )

        assert result_name == self.pvname
        assert result_value == self.index_of_opt1
        assert result_severity == expected_severity
        assert result_status == expected_status

    def test_GIVEN_enum_param_WHEN_update_event_processed_using_get_param_update_from_event_with_to_large_status_indexTHEN_index_capped_at_15(
        self,
    ):
        expected_severity = AlarmSeverity.Major
        expected_status = 32
        update = ParameterUpdateBase(self.opt1, expected_severity, expected_status)

        result_name, result_value, result_severity, result_status = (
            self.driver_helper.get_param_update_from_event(
                self.pvname, self.param.parameter_type, update
            )
        )

        assert result_name == self.pvname
        assert result_value == self.index_of_opt1
        assert result_severity == expected_severity
        assert int(result_status) == 15

    def test_GIVEN_enum_param_WHEN_update_event_processed_using_get_param_update_from_event_and_value_is_not_in_enum_THEN_value_is_set_to_minus_one_and_error_in_alarms(
        self,
    ):
        expected_severity = AlarmSeverity.Invalid
        expected_status = AlarmStatus.State
        update = ParameterUpdateBase("not an option", expected_severity, expected_status)

        result_name, result_value, result_severity, result_status = (
            self.driver_helper.get_param_update_from_event(
                self.pvname, self.param.parameter_type, update
            )
        )

        assert result_name == self.pvname
        assert result_value == (-1)
        assert result_severity == expected_severity
        assert result_status == expected_status

    def test_GIVEN_enum_param_WHEN_update_event_processed_using_get_param_update_from_event_and_value_is_None_THEN_value_is_set_to_minus_one_and_error_in_alarms(
        self,
    ):
        expected_severity = AlarmSeverity.Invalid
        expected_status = AlarmStatus.State
        update = ParameterUpdateBase(None, expected_severity, expected_status)

        result_name, result_value, result_severity, result_status = (
            self.driver_helper.get_param_update_from_event(
                self.pvname, self.param.parameter_type, update
            )
        )

        assert result_name == self.pvname
        assert result_value == (-1)
        assert result_severity == expected_severity
        assert result_status == expected_status


if __name__ == "__main__":
    unittest.main()
