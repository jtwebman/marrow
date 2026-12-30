defmodule App.MixProject do
  use Mix.Project
  def project, do: [app: :app, version: "0.1.0", deps: [{:ecto_sql, "~> 3.13"}, {:postgrex, ">= 0.0.0"}, {:jason, "~> 1.4"}]]
  def application, do: [extra_applications: [:logger]]
end
