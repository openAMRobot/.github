# The image of the steward's proof job (tools/steward_prove.py). Everything a test needs is
# installed here, because the tests of a pull request run without network.
FROM ros:jazzy-ros-base@sha256:c7f97b40c5f31c00622bad14535a1fda6cc4d650f3c4c1b21e898cb68e68f75c
RUN apt-get update \
 && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      git python3-yaml python3-jsonschema python3-pytest shellcheck yamllint ros-jazzy-rmw-cyclonedds-cpp \
 && rm -rf /var/lib/apt/lists/*
# verify.sh copies the rosdep list from here; it cannot be downloaded during a test.
ENV ROS_HOME=/opt/ros_home
RUN rosdep update --rosdistro jazzy && chmod -R a+rX /opt/ros_home
