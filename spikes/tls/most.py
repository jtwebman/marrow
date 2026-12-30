import resource, subprocess, sys
code = subprocess.run(sys.argv[1:]).returncode
r = resource.getrusage(resource.RUSAGE_CHILDREN)
print("exit %d, %d MB at most, %.0f s of CPU" % (code, r.ru_maxrss / 1024, r.ru_utime))
