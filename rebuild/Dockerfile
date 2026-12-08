# MathWorks' official MATLAB Runtime image. R2021b must match the MATLAB that compiles the binary.
# The runtime is free to redistribute; the image accepts its license (as the 2022 installer did).
FROM containers.mathworks.com/matlab-runtime:r2021b

ENV AGREE_TO_MATLAB_RUNTIME_LICENSE=yes
ENV LD_LIBRARY_PATH=/opt/matlabruntime/v911/runtime/glnxa64:/opt/matlabruntime/v911/bin/glnxa64:/opt/matlabruntime/v911/sys/os/glnxa64:/opt/matlabruntime/v911/extern/bin/glnxa64

COPY --chmod=755 HarMNqEEG HarMNqEEG.sh /usr/local/bin/
