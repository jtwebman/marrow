FROM mcr.microsoft.com/dotnet/sdk:11.0.101@sha256:d50f6bd1a60bcc7a16eb0ea542e5663a7ddba5308a35f106c53e5c4465873831
WORKDIR /app
ENV DOTNET_CLI_TELEMETRY_OPTOUT=1 DOTNET_NOLOGO=1
COPY npgsql/App.csproj npgsql/packages.lock.json ./
RUN dotnet restore --locked-mode
COPY shared/Steps.cs shared/tables.sql shared/own-types.sql shared/own-shapes.sql npgsql/*.cs ./
RUN dotnet build --no-restore -c Release -o /out
ENTRYPOINT ["dotnet", "/out/App.dll"]
