NEBULA_VERSIONs=(1.6.0 1.6.1 1.7.0 1.7.1 1.7.2 1.9.4)
ARCHs=(amd64 arm32v7)
NEBULA_ARCHs=(amd64 arm-7)
DOCKER_ARCHs=(amd64 linux/arm/v7)

LATEST_NEBULA_VERSION=1.9.4

VERSION=${VERSION:-latest}

echo "creating docker images for VERSION=$VERSION for all supported nebula versions"
for nv in ${!NEBULA_VERSIONs[@]}
do
    NEBULA_VERSION=${NEBULA_VERSIONs[$nv]}
    MULTIARCH_AMEND_CMD=""
    
    for a in ${!ARCHs[@]}
    do
        ARCH=${ARCHs[$a]}
        NEBULA_ARCH=${NEBULA_ARCHs[$a]}
        DOCKER_ARCH=${DOCKER_ARCHs[$a]}

        echo "building docker image for NEBULA_VERSION=$NEBULA_VERSION, ARCH=$ARCH, NEBULA_ARCH=$NEBULA_ARCH, DOCKER_ARCH=$DOCKER_ARCH"
        docker buildx build -t $CI_REGISTRY/$CI_PROJECT_PATH:$VERSION-$NEBULA_VERSION-linux-$ARCH \
            -f Dockerfile-linux \
            --build-arg NEBULA_VERSION=$NEBULA_VERSION \
            --build-arg ARCH=$ARCH \
            --build-arg NEBULA_ARCH=$NEBULA_ARCH \
            --build-arg VERSION=$VERSION \
            --platform $DOCKER_ARCH \
            .
        docker push $CI_REGISTRY/$CI_PROJECT_PATH:$VERSION-$NEBULA_VERSION-linux-$ARCH

        MULTIARCH_AMEND_CMD="${MULTIARCH_AMEND_CMD} --amend $CI_REGISTRY/$CI_PROJECT_PATH:$VERSION-$NEBULA_VERSION-linux-$ARCH"
    done

    echo "creating multi-arch docker image $CI_REGISTRY/$CI_PROJECT_PATH:$VERSION-$NEBULA_VERSION-linux $MULTIARCH_AMEND_CMD"
    docker manifest create $CI_REGISTRY/$CI_PROJECT_PATH:$VERSION-$NEBULA_VERSION-linux ${MULTIARCH_AMEND_CMD}
    docker manifest push $CI_REGISTRY/$CI_PROJECT_PATH:$VERSION-$NEBULA_VERSION-linux

    if [ "$LATEST_NEBULA_VERSION" = "${NEBULA_VERSION}" ]
    then
        echo "create the :$VERSION-latest-linux image tag from :$VERSION-$LATEST_NEBULA_VERSION-linux"
        docker manifest rm $CI_REGISTRY/$CI_PROJECT_PATH:$VERSION-latest-linux
        docker manifest create $CI_REGISTRY/$CI_PROJECT_PATH:$VERSION-latest-linux ${MULTIARCH_AMEND_CMD}
        docker manifest push $CI_REGISTRY/$CI_PROJECT_PATH:$VERSION-latest-linux

        # and a just plain :latest too, since we are currently not building for windows
        echo "create the :$VERSION-latest image tag from :$VERSION-$LATEST_NEBULA_VERSION-linux"
        docker manifest rm $CI_REGISTRY/$CI_PROJECT_PATH:$VERSION-latest
        docker manifest create $CI_REGISTRY/$CI_PROJECT_PATH:$VERSION-latest ${MULTIARCH_AMEND_CMD}
        docker manifest push $CI_REGISTRY/$CI_PROJECT_PATH:$VERSION-latest
    fi
done

echo "creating the latest images for this repository"

echo "creating the :latest-latest-linux image tag from :$VERSION-latest-linux"
docker manifest rm $CI_REGISTRY/$CI_PROJECT_PATH:latest-latest-linux
docker manifest create $CI_REGISTRY/$CI_PROJECT_PATH:latest-latest-linux --amend $CI_REGISTRY/$CI_PROJECT_PATH:$VERSION-latest-linux
docker manifest push $CI_REGISTRY/$CI_PROJECT_PATH:latest-latest-linux

echo "creating the :latest-linux image tag from :latest-latest-linux"
docker manifest rm $CI_REGISTRY/$CI_PROJECT_PATH:latest-linux
docker manifest create $CI_REGISTRY/$CI_PROJECT_PATH:latest-linux --amend $CI_REGISTRY/$CI_PROJECT_PATH:latest-latest-linux
docker manifest push $CI_REGISTRY/$CI_PROJECT_PATH:latest-linux

echo "creating the :latest image tag from :latest-linux"
docker manifest rm $CI_REGISTRY/$CI_PROJECT_PATH:latest
docker manifest create $CI_REGISTRY/$CI_PROJECT_PATH:latest --amend $CI_REGISTRY/$CI_PROJECT_PATH:latest-linux
docker manifest push $CI_REGISTRY/$CI_PROJECT_PATH:latest
