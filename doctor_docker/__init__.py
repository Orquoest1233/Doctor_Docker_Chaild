"""DoctorDocker – barras laterales tipo Photoshop para Krita."""
from krita import DockWidgetFactory, DockWidgetFactoryBase, Krita
from .common import MAX_BARS
from .doctor_docker import DoctorDockerDocker

for _i in range(MAX_BARS):
    # La barra 0 conserva el id original para no perder su posición recordada
    _name = "doctor_docker" if _i == 0 else "doctor_docker_{}".format(_i)
    Krita.instance().addDockWidgetFactory(DockWidgetFactory(
        _name,
        DockWidgetFactoryBase.DockLeft,
        (lambda i=_i: DoctorDockerDocker(bar_index=i)),
    ))