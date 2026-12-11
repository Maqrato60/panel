import QtQuick 2.0;
import calamares.slideshow 1.0;

Presentation {
    id: presentation

    Timer {
        interval: 6000
        running: presentation.activatedInCalamares
        repeat: true
        onTriggered: presentation.goToNextSlide()
    }

    function onActivate() { }
    function onLeave() { }

    Slide {
        Rectangle { anchors.fill: parent; color: "#1b1430" }
        Text {
            anchors.centerIn: parent
            horizontalAlignment: Text.AlignHCenter
            color: "#ffffff"; font.pixelSize: 26; wrapMode: Text.WordWrap; width: parent.width * 0.8
            text: "Instaluję MietekOS…<br/><br/><font color='#d9cdf5' size='4'>Wszystko w jednym miejscu: internet, biuro, muzyka, filmy, gry.</font>"
        }
    }
    Slide {
        Rectangle { anchors.fill: parent; color: "#2c1a4d" }
        Text {
            anchors.centerIn: parent
            horizontalAlignment: Text.AlignHCenter
            color: "#ffffff"; font.pixelSize: 24; wrapMode: Text.WordWrap; width: parent.width * 0.8
            text: "Sklep z aplikacjami<br/><br/><font color='#d9cdf5' size='4'>Tysiące darmowych programów do doinstalowania jednym kliknięciem.</font>"
        }
    }
    Slide {
        Rectangle { anchors.fill: parent; color: "#4a1f5c" }
        Text {
            anchors.centerIn: parent
            horizontalAlignment: Text.AlignHCenter
            color: "#ffffff"; font.pixelSize: 24; wrapMode: Text.WordWrap; width: parent.width * 0.8
            text: "Prawie gotowe!<br/><br/><font color='#d9cdf5' size='4'>Po restarcie wyjmij pendrive i ciesz się swoim systemem.</font>"
        }
    }
}
