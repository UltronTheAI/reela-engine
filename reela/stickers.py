def sticker_paths(store,names):
    return [p for n in names if (p:=store.resolve(n,'sticker'))]
