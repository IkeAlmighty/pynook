from vm.values.core import NkValue

class NkBool(NkValue): 

    def __init__(self, value):

        if value == 'true':
            self.value = True
        elif value == 'false':
            self.value = False

        elif value == True or value == False:
            self.value = value

        else: 
            raise Exception('invalid input value')

NK_TRUE = NkBool(True)
NK_FALSE = NkBool(False)
