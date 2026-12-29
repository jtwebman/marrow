FROM golang:1.27.5-bookworm@sha256:d545147393d9f53226bb60624f0f53a6173493c9d3eb456ec800e15b9152036e AS build
WORKDIR /app
COPY pgx/go.mod pgx/go.sum ./
RUN go mod download
COPY shared/steps.go shared/sql.go shared/own-types.sql shared/own-shapes.sql pgx/*.go ./
RUN CGO_ENABLED=0 go build -o /app/app .

FROM scratch
COPY --from=build /app/app /app
ENTRYPOINT ["/app"]
