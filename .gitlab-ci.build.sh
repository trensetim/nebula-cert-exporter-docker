#!/usr/bin/env bash
set -e

ARCHs=(amd64 arm32v7)
DOCKER_ARCHs=(amd64 linux/arm/v7)

VERSION=${VERSION:-latest}

echo "creating docker images for VERSION=$VERSION and archs=[${ARCHs[@]}]"
MULTIARCH_AMEND_CMD=""
for a in ${!ARCHs[@]}
do
    ARCH=${ARCHs[$a]}
    DOCKER_ARCH=${DOCKER_ARCHs[$a]}

    echo "building docker image for ARCH=$ARCH, DOCKER_ARCH=$DOCKER_ARCH"
    docker buildx build -t $CI_REGISTRY/$CI_PROJECT_PATH:$VERSION-linux-$ARCH \
        -f Dockerfile-linux \
        --build-arg ARCH=$ARCH \
        --build-arg VERSION=$VERSION \
        --platform "$DOCKER_ARCH" \
        --load \
        .
    docker push $CI_REGISTRY/$CI_PROJECT_PATH:$VERSION-linux-$ARCH

    MULTIARCH_AMEND_CMD="${MULTIARCH_AMEND_CMD} --amend $CI_REGISTRY/$CI_PROJECT_PATH:$VERSION-linux-$ARCH"
done

echo "creating multi-arch docker manifest $CI_REGISTRY/$CI_PROJECT_PATH:$VERSION-linux $MULTIARCH_AMEND_CMD"
docker manifest create $CI_REGISTRY/$CI_PROJECT_PATH:$VERSION-linux ${MULTIARCH_AMEND_CMD}
docker manifest push $CI_REGISTRY/$CI_PROJECT_PATH:$VERSION-linux

echo "creating the latest images for this repository"

if [ "$VERSION" != "latest" ]; then
    echo "creating the :latest-linux image manifest"
    docker manifest create $CI_REGISTRY/$CI_PROJECT_PATH:latest-linux ${MULTIARCH_AMEND_CMD}
    docker manifest push $CI_REGISTRY/$CI_PROJECT_PATH:latest-linux
fi

echo "creating the :latest image manifest"
docker manifest create $CI_REGISTRY/$CI_PROJECT_PATH:latest ${MULTIARCH_AMEND_CMD}
docker manifest push $CI_REGISTRY/$CI_PROJECT_PATH:latest
