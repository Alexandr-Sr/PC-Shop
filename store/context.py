def cart_count(request):
    return {"cart_count": sum(int(x) for x in request.session.get("cart", {}).values())}
