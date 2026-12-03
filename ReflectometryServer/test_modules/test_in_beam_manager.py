import unittest
from unittest.mock import Mock, patch

import pytest

from ReflectometryServer.axis import DirectCalcAxis, InitUpdate, ParkingSequenceUpdate
from ReflectometryServer.beam_path_calc import InBeamManager
from ReflectometryServer.exceptions import BeamlineConfigurationInvalidException
from ReflectometryServer.geometry import ChangeAxis
from ReflectometryServer.test_modules.utils import no_autosave


class TestInBeamManager:
    def set_up_beam_manager(
        self,
        current_parking_axis,
        axis_park_indexs=None,
        number_of_axes=1,
        axis_park_sequence_counts=None,
    ):
        axes_rbv = {}
        axes_rbv_list = []
        axes_sp = {}
        axes_sp_list = []
        if axis_park_indexs is None:
            axis_park_indexs = [current_parking_axis] * number_of_axes
        for axis_park_index, change_axis in zip(
            axis_park_indexs, list(ChangeAxis)[:number_of_axes]
        ):
            axis_rbv = DirectCalcAxis(change_axis)
            axis_rbv.park_sequence_count = axis_park_index
            axes_rbv[change_axis] = axis_rbv
            axes_rbv_list.append(axis_rbv)
            axis_sp = DirectCalcAxis(change_axis)
            axis_sp.park_sequence_count = axis_park_index
            axes_sp[change_axis] = axis_sp
            axes_sp_list.append(axis_sp)

        beam_manager_rbv = InBeamManager("comp")
        beam_manager_rbv.add_axes(axes_rbv)
        beam_manager_sp = InBeamManager("comp")
        beam_manager_sp.add_axes(axes_sp)
        beam_manager_sp.add_rbv_in_beam_manager(beam_manager_rbv)

        if axis_park_sequence_counts is None:
            axis_park_sequence_counts = [1] * number_of_axes
        for axis_rbv, axis_sp, park_sequence_count in zip(
            axes_rbv_list, axes_sp_list, axis_park_sequence_counts
        ):
            axis_rbv.park_sequence_count = park_sequence_count
            axis_sp.park_sequence_count = park_sequence_count

        beam_manager_sp.parking_index = current_parking_axis
        return axes_rbv_list, beam_manager_sp

    @patch(
        "ReflectometryServer.beam_path_calc.parking_index_autosave.read_parameter",
        new=Mock(return_value=None),
    )
    def test_GIVEN_in_beam_manager_with_one_axis_parking_starting_in_beam_WHEN_axis_finishing_sequence_THEN_beam_manager_sp_sequence_is_updated(
        self,
    ):
        current_parking_axis = 0
        axis, beam_manager_sp = self.set_up_beam_manager(
            current_parking_axis, axis_park_indexs=[None], axis_park_sequence_counts=[4]
        )

        beam_manager_sp.set_is_in_beam(False)
        axis[0].parking_index = current_parking_axis

        assert beam_manager_sp.parking_index == (current_parking_axis + 1)

    @patch(
        "ReflectometryServer.beam_path_calc.parking_index_autosave.read_parameter",
        new=Mock(return_value=None),
    )
    def test_GIVEN_in_beam_manager_with_one_axis_parking_starting_at_first_park_postion_WHEN_axis_finishing_sequence_THEN_beam_manager_sp_sequence_is_updated(
        self,
    ):
        current_parking_axis = 1
        axis, beam_manager_sp = self.set_up_beam_manager(
            current_parking_axis, axis_park_indexs=[0], axis_park_sequence_counts=[3]
        )

        beam_manager_sp.set_is_in_beam(False)
        axis[0].parking_index = current_parking_axis

        assert beam_manager_sp.parking_index == (current_parking_axis + 1)

    def test_GIVEN_in_beam_manager_with_one_axis_parking_starting_at_last_park_postion_WHEN_axis_finishing_sequence_THEN_beam_manager_sp_sequence_is_not_updated_updated(
        self,
    ):
        current_parking_axis = 1
        axis, beam_manager_sp = self.set_up_beam_manager(
            current_parking_axis,
            axis_park_indexs=[0],
            axis_park_sequence_counts=[current_parking_axis + 1],
        )

        beam_manager_sp.set_is_in_beam(False)
        axis[0].parking_index = current_parking_axis

        assert beam_manager_sp.parking_index == current_parking_axis

    def test_GIVEN_in_beam_manager_with_one_axis_component_unparking_WHEN_axis_finishing_sequence_THEN_beam_manager_sp_sequence_is_updated(
        self,
    ):
        current_parking_axis = 2
        axis, beam_manager_sp = self.set_up_beam_manager(current_parking_axis, axis_park_indexs=[3])

        beam_manager_sp.set_is_in_beam(True)
        axis[0].parking_index = current_parking_axis

        assert beam_manager_sp.parking_index == (current_parking_axis - 1)

    def test_GIVEN_in_beam_manager_with_one_axis_component_unparking_last_step_WHEN_axis_finishing_sequence_THEN_beam_manager_sp_sequence_is_updated_to_None(
        self,
    ):
        current_parking_axis = 0
        axis, beam_manager_sp = self.set_up_beam_manager(
            current_parking_axis, axis_park_indexs=[1], axis_park_sequence_counts=[2]
        )

        beam_manager_sp.set_is_in_beam(True)
        axis[0].parking_index = current_parking_axis

        assert beam_manager_sp.parking_index is None

    def test_GIVEN_in_beam_manager_with_one_axis_component_unparking_at_end_of_sequence_WHEN_axis_finishing_sequence_THEN_beam_manager_sp_sequence_is_not_updated(
        self,
    ):
        current_parking_axis = None
        axis, beam_manager_sp = self.set_up_beam_manager(
            current_parking_axis, axis_park_indexs=[0], axis_park_sequence_counts=[2]
        )

        beam_manager_sp.set_is_in_beam(True)
        axis[0].parking_index = current_parking_axis

        assert beam_manager_sp.parking_index is None

    def test_GIVEN_in_beam_manager_with_one_axis_WHEN_axis_finishing_at_different_sequence_index_THEN_beam_manager_sp_sequence_is_not_updated(
        self,
    ):
        current_parking_axis = 1
        axis, beam_manager_sp = self.set_up_beam_manager(
            current_parking_axis, axis_park_sequence_counts=[4]
        )

        beam_manager_sp.set_is_in_beam(True)
        axis[0].parking_index = current_parking_axis + 1

        assert beam_manager_sp.parking_index == current_parking_axis

    def test_GIVEN_in_beam_manager_with_one_axis_WHEN_axis_finishing_un_parked_THEN_beam_manager_sp_sequence_is_not_updated(
        self,
    ):
        current_parking_axis = 1
        axis, beam_manager_sp = self.set_up_beam_manager(
            current_parking_axis, axis_park_sequence_counts=[1]
        )

        axis[0].parking_index = current_parking_axis

        assert beam_manager_sp.parking_index == current_parking_axis

    def test_GIVEN_in_beam_manager_with_two_axis_WHEN_one_axis_at_end_one_not_THEN_beam_manager_sp_sequence_is_not_updated(
        self,
    ):
        current_parking_axis = 0
        axis, beam_manager_sp = self.set_up_beam_manager(
            current_parking_axis,
            axis_park_indexs=[None, None],
            number_of_axes=2,
            axis_park_sequence_counts=[2, 2],
        )

        beam_manager_sp.set_is_in_beam(False)
        axis[0].parking_index = None
        axis[1].parking_index = current_parking_axis

        assert beam_manager_sp.parking_index == current_parking_axis

    def test_GIVEN_in_beam_manager_with_two_axis_WHEN_one_axis_at_end_one_not_other_way_round_THEN_beam_manager_sp_sequence_is_not_updated(
        self,
    ):
        current_parking_axis = 0
        axis, beam_manager_sp = self.set_up_beam_manager(
            current_parking_axis,
            axis_park_indexs=[None, None],
            number_of_axes=2,
            axis_park_sequence_counts=[2, 2],
        )

        beam_manager_sp.set_is_in_beam(False)
        axis[1].parking_index = None
        axis[0].parking_index = current_parking_axis

        assert beam_manager_sp.parking_index == current_parking_axis

    @no_autosave
    def test_GIVEN_in_beam_manager_with_two_axis_WHEN_both_axis_at_end_THEN_beam_manager_sp_sequence_is_updated(
        self,
    ):
        current_parking_axis = 1
        axis, beam_manager_sp = self.set_up_beam_manager(
            current_parking_axis,
            axis_park_indexs=[0, 0],
            number_of_axes=2,
            axis_park_sequence_counts=[3, 3],
        )

        beam_manager_sp.set_is_in_beam(False)
        axis[1].parking_index = current_parking_axis
        axis[0].parking_index = current_parking_axis

        assert beam_manager_sp.parking_index == (current_parking_axis + 1)

    def test_GIVEN_in_beam_manager_is_in_WHEN_set_out_THEN_goes_to_first_parking_sequence(self):
        current_parking_axis = None
        _axis, beam_manager_sp = self.set_up_beam_manager(current_parking_axis, number_of_axes=2)

        beam_manager_sp.set_is_in_beam(False)
        result = beam_manager_sp.parking_index

        assert result == 0

    def test_GIVEN_in_beam_manager_is_already_out_WHEN_set_out_THEN_parking_sequence_not_reset(
        self,
    ):
        current_parking_axis = 2
        _axis, beam_manager_sp = self.set_up_beam_manager(current_parking_axis, number_of_axes=2)

        beam_manager_sp.set_is_in_beam(False)
        result = beam_manager_sp.parking_index

        assert result == current_parking_axis

    @pytest.mark.parametrize("park_sequence_count", [[5], [2]])
    @patch(
        "ReflectometryServer.beam_path_calc.parking_index_autosave.read_parameter",
        new=Mock(return_value=None),
    )
    def test_GIVEN_in_beam_manager_is_out_WHEN_set_in_THEN_goes_to_first_parking_sequence(
        self, park_sequence_count
    ):
        current_parking_axis = park_sequence_count[0] - 1

        _axis, beam_manager_sp = self.set_up_beam_manager(
            current_parking_axis, number_of_axes=1, axis_park_sequence_counts=park_sequence_count
        )

        beam_manager_sp.set_is_in_beam(True)
        result = beam_manager_sp.parking_index

        assert result == (park_sequence_count[0] - 2)

    @patch(
        "ReflectometryServer.beam_path_calc.parking_index_autosave.read_parameter",
        new=Mock(return_value=None),
    )
    def test_GIVEN_in_beam_manager_is_out_with_length_1_parking_sequence_WHEN_set_in_THEN_goes_to_first_parking_sequence(
        self,
    ):
        park_sequence_count = [1]
        current_parking_axis = park_sequence_count[0] - 1

        _axis, beam_manager_sp = self.set_up_beam_manager(
            current_parking_axis, number_of_axes=1, axis_park_sequence_counts=park_sequence_count
        )

        beam_manager_sp.set_is_in_beam(True)
        result = beam_manager_sp.parking_index

        assert result is None

    @patch("ReflectometryServer.beam_path_calc.parking_index_autosave")
    def test_GIVEN_sequence_WHEN_changes_parking_index_THEN_parking_index_auto_saved(
        self, auto_save
    ):
        auto_save.read_parameter.return_value = None
        comp_name = "comp"
        expected_name = f"{comp_name}_parking_index"
        in_beam_manager = InBeamManager(comp_name)
        axis = DirectCalcAxis(ChangeAxis.POSITION)
        in_beam_manager.add_axes({ChangeAxis.POSITION: axis})
        axis.park_sequence_count = 1
        axis.trigger_listeners(InitUpdate())

        in_beam_manager.set_is_in_beam(False)

        auto_save.write_parameter.assert_called_with(expected_name, 0)

    def test_GIVEN_in_beam_manager_with_two_axis_with_sequences_of_different_lengths_WHEN_init_THEN_config_error(
        self,
    ):
        with pytest.raises(BeamlineConfigurationInvalidException):
            self.set_up_beam_manager(
                None,
                axis_park_indexs=[None, None],
                axis_park_sequence_counts=[2, 3],
                number_of_axes=2,
            )

    @patch(
        "ReflectometryServer.beam_path_calc.parking_index_autosave.read_parameter",
        new=Mock(return_value=2),
    )
    def test_GIVEN_in_beam_manager_WHEN_parking_sequence_fires_but_no_set_in_beam_called_THEN_next_sequence_is_not_triggered(
        self,
    ):
        # on setup if we get a sequence finished at the last entry but the beam is in because we haven't setup all
        # axes yet then we should not get movement
        unchanged_value = 100
        axis = DirectCalcAxis(ChangeAxis.POSITION)
        axis.parking_index = unchanged_value
        beam_path_set_point = InBeamManager("name")
        beam_path_set_point.add_axes({ChangeAxis.POSITION: axis})
        axis.park_sequence_count = 1

        beam_path_set_point._on_at_parking_sequence_position(ParkingSequenceUpdate(2))

        assert axis.parking_index == unchanged_value


if __name__ == "__main__":
    unittest.main()
