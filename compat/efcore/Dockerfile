FROM mcr.microsoft.com/dotnet/sdk:11.0.101@sha256:d50f6bd1a60bcc7a16eb0ea542e5663a7ddba5308a35f106c53e5c4465873831
WORKDIR /app
ENV DOTNET_CLI_TELEMETRY_OPTOUT=1 DOTNET_NOLOGO=1 DOTNET_CLI_HOME=/tmp PATH="/tools:${PATH}"
RUN dotnet tool install dotnet-ef --version 11.0.1 --tool-path /tools
COPY efcore/App.csproj efcore/packages.lock.json ./
RUN dotnet restore --locked-mode
COPY shared/Steps.cs efcore/*.cs ./
COPY efcore/Migrations Migrations
RUN dotnet build --no-restore
ENTRYPOINT ["dotnet", "bin/Debug/net11.0/App.dll"]
