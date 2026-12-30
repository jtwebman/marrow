FROM ruby:3.4-slim-bookworm@sha256:1485de241ece6ca3bab3b2c89c5ada167037b49c2e0ffa69e444bd2edba9c97c
RUN apt-get update && apt-get install -y --no-install-recommends build-essential libpq-dev libyaml-dev && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY ruby/Gemfile ruby/Gemfile.lock ./
RUN bundle install
COPY ruby/app.rb ./
ENTRYPOINT ["bundle", "exec", "ruby", "app.rb"]
