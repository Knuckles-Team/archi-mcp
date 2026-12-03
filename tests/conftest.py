def build_exchange_fixture(path):
    """Three services, two application components, one process, one capability and one view."""
    from archimate_mcp.api.api_client_archi import ArchiApi

    api = ArchiApi(model_path=str(path), autoload=False)
    api.new_model("Exchange fixture")
    services = [api.add_element("ApplicationService", f"Service {n}") for n in "ABC"]
    components = [
        api.add_element("ApplicationComponent", f"Component {n}") for n in "12"
    ]
    process = api.add_element("BusinessProcess", "Order handling")
    capability = api.add_element("Capability", "Fulfilment")
    api.add_relationship("Realization", components[0], services[0])
    view = api.create_view("Landscape")
    for element in (*services, *components, process, capability):
        api.add_element_to_view(view, element)
    api.save()
    return path
