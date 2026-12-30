FROM maven:3-eclipse-temurin-25@sha256:76d19431f9ac48f100fc7b0ba10590c643816dfbe302edc8edeca954c4772cbd
WORKDIR /app
COPY java/pom.xml ./
RUN mvn -q -B dependency:go-offline dependency:copy-dependencies -DoutputDirectory=/lib || mvn -q -B dependency:copy-dependencies -DoutputDirectory=/lib
COPY java/App.java java/Note.java ./
RUN javac -parameters -cp '/lib/*' -d /out App.java Note.java
ENTRYPOINT ["java", "-cp", "/out:/lib/*", "App"]
