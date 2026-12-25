#!/bin/bash
# stands in for python in the capture scripts: puts the command on the list instead of running it
printf '%q ' "$@" >> /tmp/capq; echo >> /tmp/capq
