# Reuse the published 2022 image so the OS, MATLAB Runtime (R2021b Update 4),
# wrapper script and environment stay identical. Only the application binary changes.
FROM tk11br/harmnqeeg:1.0.0
COPY HarMNqEEG /usr/HarMNqEEG/application/HarMNqEEG
RUN chmod 755 /usr/HarMNqEEG/application/HarMNqEEG
