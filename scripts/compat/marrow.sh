# For compat.sh and first.sh: builds Marrow into the volume $bin, and again only when its sources change. Needs $me.
bin=marrow-compat-bin-$me
sources=$(git ls-files -s -- apps/marrow pkg package.lock workspace.blood docker | cat - <(git diff HEAD -- apps/marrow pkg package.lock workspace.blood docker) | git hash-object --stdin)
if [ "$(docker run --rm -v "$bin:/marrow" --entrypoint cat marrow-dev /marrow/sources 2>/dev/null)" != "$sources" ]; then
  echo "building Marrow"
  DOCKER_ARGS="-v $bin:/marrow" scripts/linux.sh bash -c "mkdir -p build && blood pkg fetch && blood build marrow_app.main -o build/marrow && cp build/marrow /marrow/marrow && echo $sources > /marrow/sources"
fi
