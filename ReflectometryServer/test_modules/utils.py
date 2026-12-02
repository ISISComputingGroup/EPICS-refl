"""
Utils for testing
"""

import functools
from collections.abc import Iterable
from math import fabs
from unittest.mock import Mock, patch

from ReflectometryServer import file_io

DEFAULT_TEST_TOLERANCE = 1e-9


class IsPositionAndAngle:
    """
    Matcher for the beam object

    Checks that the beam values are all the same
    """

    def __init__(self, expected_beam, do_compare_angle, tolerance=None):
        self.expected_position_and_angle = expected_beam
        self.compare_angle = do_compare_angle
        if tolerance is None:
            self._tolerance = DEFAULT_TEST_TOLERANCE
        else:
            self._tolerance = tolerance

    def __eq__(self, beam: object) -> bool:
        """
        Does the beam given match the expected beam
        :param beam: beam given
        :return: True if it matches; False otherwise
        """
        if (
            not hasattr(beam, "z")
            or not hasattr(beam, "y")
            or (self.compare_angle and not hasattr(beam, "angle"))
        ):
            return False
        return (
            fabs(beam.z - self.expected_position_and_angle.z) <= self._tolerance
            and fabs(beam.y - self.expected_position_and_angle.y) <= self._tolerance
            and (
                not self.compare_angle
                or fabs(beam.angle - self.expected_position_and_angle.angle) <= self._tolerance
            )
        )

    def __repr__(self) -> str:
        if self.compare_angle:
            return str(self.expected_position_and_angle)
        return "{} (compare position to within {})".format(
            self.expected_position_and_angle, self._tolerance
        )


def position_and_angle(expected_beam, tolerance=None):
    """
    PositionAndAngle matcher.
    Args:
        expected_beam: expected beam to match.
        tolerance: tolerance within which the number need to be

    Returns: the matcher for the beam

    """
    return IsPositionAndAngle(expected_beam, True, tolerance)


def position(expected_position, tolerance=None):
    """
    Position matcher.
    Args:
        expected_position: expected position to match.
        tolerance: tolerance within which the number need to be

    Returns: the matcher for the position

    """
    return IsPositionAndAngle(expected_position, False, tolerance)


def contains_in_any_order(actual: Iterable, expected: Iterable) -> bool:
    """
    Returns: True if actual has the same items as expected, in any order
    """
    remaining = list(expected)
    for item in actual:
        if item not in remaining:
            return False
        remaining.remove(item)
    return not remaining


def only_contains(actual: Iterable, allowed: Iterable) -> bool:
    """
    Returns: True if actual is not empty and every item in it is in allowed
    """
    actual = list(actual)
    return len(actual) > 0 and all(item in allowed for item in actual)


def setup_autosave(float_param_inits, bool_param_inits):
    """
    Setup the autosave to return specific values
    Args:
        float_param_inits: dictionary of autosave parameter names and there float values
        bool_param_inits:  dictionary of autosave parameter names and there bool values
    """

    def auto_save_stub_float(key, default):
        auto_save = float_param_inits
        return auto_save.get(key, default)

    def auto_save_stub_bool(key, default):
        auto_save = bool_param_inits
        return auto_save.get(key, default)

    file_io.param_float_autosave.read_parameter = auto_save_stub_float
    file_io.param_bool_autosave.read_parameter = auto_save_stub_bool


def create_parameter_with_initial_value(init_value, param_class, *args, **kwargs):
    """
    Create a beamline parameter and initialise the setpoint value as would be done on start of parameter. This is done
    by faking an autosave, but could be done by calling an initalisation motor listener but that is more complicated.
    Args:
        init_value: initial value
        param_class: class of parameter to create
        args: args you pass to the param class
        kwargs: kwargs you pass to the param class

    Returns: parameter

    """
    name = kwargs.get("name", args[0])
    setup_autosave({name: init_value}, {})
    kwargs["autosave"] = True
    return param_class(*args, **kwargs)


def no_autosave(func):
    """
    A wrapper to make setup and tests not load autosave values
    """

    @patch(
        "ReflectometryServer.parameters.param_float_autosave.read_parameter",
        new=Mock(return_value=None),
    )  # use new so that we don't create another argument
    @patch(
        "ReflectometryServer.parameters.param_bool_autosave.read_parameter",
        new=Mock(return_value=None),
    )
    @patch(
        "ReflectometryServer.parameters.param_string_autosave.read_parameter",
        new=Mock(return_value=None),
    )
    @patch(
        "ReflectometryServer.beam_path_calc.parking_index_autosave.read_parameter",
        new=Mock(return_value=None),
    )
    @patch(
        "ReflectometryServer.beam_path_calc.disable_mode_autosave.read_parameter",
        new=Mock(return_value=None),
    )
    @patch("ReflectometryServer.beamline.mode_autosave.read_parameter", new=Mock(return_value=None))
    @patch(
        "ReflectometryServer.pv_wrapper.velocity_float_autosave.read_parameter",
        new=Mock(return_value=None),
    )
    @patch(
        "ReflectometryServer.pv_wrapper.velocity_bool_autosave.read_parameter",
        new=Mock(return_value=None),
    )
    def _patched(*args: object, **kwargs: object) -> object:
        return func(*args, **kwargs)

    # plain wrapper so pytest sees a "self" argument (setup_method) and the real signature
    @functools.wraps(func)
    def _wrapper(self: object, *args: object, **kwargs: object) -> object:
        return _patched(self, *args, **kwargs)

    return _wrapper
