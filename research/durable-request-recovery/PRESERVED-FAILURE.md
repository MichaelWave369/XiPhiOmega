# Preserved qualification failure

The first CPU test exited 1 after the pre-claim recovery child exited 0. The runner rejected all stderr, including this existing-PyTorch warning:

> UserWarning: Failed to initialize NumPy: No module named 'numpy'

No acceptance credit was taken for that run. The revised runner retains this specific nonfatal warning in numbered child observations and continues to refuse any unrecognized stderr. The scalar comparator and CPU computation do not use NumPy. No dependency was installed. The failed source had SHA-256 22d34b557f934a3adbf9679b4fb7b260a5d4417f54362c8e34d30c0c9e18dd39.
