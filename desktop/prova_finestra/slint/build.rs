fn main() {
    let c = slint_build::CompilerConfiguration::new().with_style("fluent-dark".into()).embed_resources(slint_build::EmbedResourcesKind::EmbedFiles);
    slint_build::compile_with_config("ui/finestra.slint", c).expect("finestra.slint");
}
